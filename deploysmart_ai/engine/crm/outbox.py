"""Outbox: every CRM write is a job in data/crm_outbox.db, done by a background worker. The customer's form never
waits for (or fails because of) a CRM. Retries back off 30 s, 1 min, 2 min ... up to 1 h; after 12 attempts, or on an
error that retrying cannot fix (4xx other than 408/425/429), the job is 'dead' and shown in the admin with the reason.

Jobs are idempotent: one (connector, op, ref) row; enqueueing the same job again resets it to pending (e.g. a rerun).
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Callable, Dict, Optional

MAX_ATTEMPTS = 12
SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, connector TEXT, op TEXT, ref TEXT, payload TEXT, status TEXT,
  attempts INTEGER DEFAULT 0, next_at REAL, last_error TEXT, result TEXT, created REAL, updated REAL,
  UNIQUE(connector, op, ref));
CREATE INDEX IF NOT EXISTS jobs_due ON jobs(status, next_at);
"""


class Outbox:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._c() as c:
            c.executescript(SCHEMA)
        self._thread: Optional[threading.Thread] = None
        self._stop = threading.Event()
        self._wake = threading.Event()

    def _c(self):
        c = sqlite3.connect(self.path, timeout=30)
        c.row_factory = sqlite3.Row
        return c

    def enqueue(self, connector: str, op: str, ref: str, payload: dict) -> int:
        now = time.time()
        with self._lock, self._c() as c:
            c.execute("INSERT INTO jobs (connector, op, ref, payload, status, attempts, next_at, created, updated) "
                      "VALUES (?,?,?,?, 'pending', 0, ?, ?, ?) ON CONFLICT(connector, op, ref) DO UPDATE SET "
                      "payload=excluded.payload, status='pending', attempts=0, next_at=excluded.next_at, last_error=NULL, "
                      "updated=excluded.updated", (connector, op, ref, json.dumps(payload, default=str), now, now, now))
            jid = c.execute("SELECT id FROM jobs WHERE connector=? AND op=? AND ref=?", (connector, op, ref)).fetchone()[0]
        self._wake.set()
        return jid

    def due(self, limit: int = 20) -> list:
        with self._c() as c:
            return [dict(r) for r in c.execute("SELECT * FROM jobs WHERE status='pending' AND next_at<=? ORDER BY next_at LIMIT ?",
                                               (time.time(), limit))]

    def finish(self, jid: int, result: dict) -> None:
        with self._lock, self._c() as c:
            c.execute("UPDATE jobs SET status='done', result=?, last_error=NULL, updated=? WHERE id=?",
                      (json.dumps(result, default=str)[:20000], time.time(), jid))

    def fail(self, jid: int, attempts: int, err: str, retry: bool) -> None:
        n = attempts + 1
        dead = (not retry) or n >= MAX_ATTEMPTS
        with self._lock, self._c() as c:
            c.execute("UPDATE jobs SET status=?, attempts=?, last_error=?, next_at=?, updated=? WHERE id=?",
                      ("dead" if dead else "pending", n, err[:500], time.time() + min(3600, 30 * 2 ** (n - 1)), time.time(), jid))

    def retry(self, jid: int) -> bool:
        with self._lock, self._c() as c:
            n = c.execute("UPDATE jobs SET status='pending', attempts=0, next_at=?, updated=? WHERE id=? AND status IN ('dead','pending')",
                          (time.time(), time.time(), jid)).rowcount
        self._wake.set()
        return bool(n)

    def get(self, connector: str, op: str, ref: str) -> Optional[dict]:
        with self._c() as c:
            r = c.execute("SELECT * FROM jobs WHERE connector=? AND op=? AND ref=?", (connector, op, ref)).fetchone()
        return dict(r) if r else None

    def list(self, limit: int = 50) -> list:
        with self._c() as c:
            rows = [dict(r) for r in c.execute("SELECT id, connector, op, ref, status, attempts, last_error, updated FROM jobs "
                                                "ORDER BY updated DESC LIMIT ?", (limit,))]
            stats = {r[0]: r[1] for r in c.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status")}
        return [stats, rows]

    def forget(self, ref_prefix: str) -> int:
        with self._lock, self._c() as c:
            return c.execute("DELETE FROM jobs WHERE ref LIKE ?", (ref_prefix + "%",)).rowcount

    def run_once(self, handler: Callable[[dict], dict]) -> Dict[str, int]:
        from .http import CRMError
        st = {"done": 0, "failed": 0}
        for j in self.due():
            try:
                res = handler(j)
                self.finish(j["id"], res or {})
                st["done"] += 1
            except CRMError as e:
                self.fail(j["id"], j["attempts"], str(e), e.retry)
                st["failed"] += 1
            except Exception as e:  # noqa: BLE001  unexpected: retry, the admin sees the error
                self.fail(j["id"], j["attempts"], f"{type(e).__name__}: {e}", True)
                st["failed"] += 1
        return st

    def start(self, handler: Callable[[dict], dict], interval: float = 30.0) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()

        def loop():
            while not self._stop.is_set():
                try:
                    self.run_once(handler)
                except Exception:  # noqa: BLE001
                    pass
                self._wake.wait(interval)
                self._wake.clear()
        self._thread = threading.Thread(target=loop, name="crm-outbox", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
