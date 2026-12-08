"""SQLite persistence (stdlib). One file: data/readiness.db."""
from __future__ import annotations

import json
import secrets
import sqlite3
import threading
import time
import uuid
from pathlib import Path

_LOCK = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS assessments (
  id TEXT PRIMARY KEY, token TEXT NOT NULL, created REAL NOT NULL, updated REAL NOT NULL,
  status TEXT NOT NULL, stage TEXT, company TEXT, email TEXT, name TEXT,
  profile TEXT, answers TEXT, files TEXT, result TEXT, council TEXT, route TEXT,
  cost TEXT, pdf TEXT, call_start TEXT, email_status TEXT, error TEXT
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, aid TEXT NOT NULL, ts REAL NOT NULL, stage TEXT, message TEXT, data TEXT
);
CREATE INDEX IF NOT EXISTS ev_aid ON events(aid, id);
"""
JSON_COLS = ("profile", "answers", "files", "result", "council", "route", "cost", "email_status", "booking")
ADDED_COLUMNS = {"booking": "TEXT", "integration_pulled": "REAL", "pdf_lite": "TEXT", "full_released": "REAL"}          # columns added after release 1.0 (existing databases are migrated in place)


class Store:
    def __init__(self, path: Path):
        self.path = path
        with self._c() as c:
            c.executescript(SCHEMA)
            have = {r[1] for r in c.execute("PRAGMA table_info(assessments)")}
            for col, typ in ADDED_COLUMNS.items():
                if col not in have:
                    c.execute(f"ALTER TABLE assessments ADD COLUMN {col} {typ}")

    def _c(self):
        c = sqlite3.connect(self.path, timeout=30)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        return c

    def create(self, profile: dict, answers: dict, call_start: str | None) -> tuple[str, str]:
        aid = uuid.uuid4().hex[:12]
        tok = secrets.token_urlsafe(18)
        now = time.time()
        with _LOCK, self._c() as c:
            c.execute("INSERT INTO assessments(id,token,created,updated,status,stage,company,email,name,profile,answers,"
                      "files,call_start) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (aid, tok, now, now, "queued", "queued", profile.get("company"), profile.get("email"),
                       profile.get("name"), json.dumps(profile), json.dumps(answers), "[]", call_start))
        return aid, tok

    def update(self, aid: str, **fields) -> None:
        if not fields:
            return
        fields["updated"] = time.time()
        cols, vals = [], []
        for k, v in fields.items():
            cols.append(f"{k}=?")
            vals.append(json.dumps(v) if k in JSON_COLS and not isinstance(v, str) else v)
        with _LOCK, self._c() as c:
            c.execute(f"UPDATE assessments SET {', '.join(cols)} WHERE id=?", (*vals, aid))  # noqa: S608 - fixed column names

    def get(self, aid: str) -> dict | None:
        with self._c() as c:
            r = c.execute("SELECT * FROM assessments WHERE id=?", (aid,)).fetchone()
        return self._row(r) if r else None

    def list(self, limit: int = 200) -> list[dict]:
        with self._c() as c:
            rows = c.execute("SELECT * FROM assessments ORDER BY created DESC LIMIT ?", (limit,)).fetchall()
        return [self._row(r) for r in rows]

    def taken_slots(self) -> set[str]:
        with self._c() as c:
            return {r[0] for r in c.execute("SELECT call_start FROM assessments WHERE call_start IS NOT NULL "
                                            "AND status != 'failed'").fetchall()}

    def by_email(self, email: str) -> list[dict]:
        with self._c() as c:
            rows = c.execute("SELECT * FROM assessments WHERE lower(email)=lower(?)", (email,)).fetchall()
        return [self._row(r) for r in rows]

    def delete(self, aid: str) -> None:
        with _LOCK, self._c() as c:
            c.execute("DELETE FROM events WHERE aid=?", (aid,))
            c.execute("DELETE FROM assessments WHERE id=?", (aid,))

    def event(self, aid: str, stage: str, message: str, data: dict | None = None) -> None:
        with _LOCK, self._c() as c:
            c.execute("INSERT INTO events(aid,ts,stage,message,data) VALUES(?,?,?,?,?)",
                      (aid, time.time(), stage, message, json.dumps(data or {})))

    def events(self, aid: str, after: int = 0) -> list[dict]:
        with self._c() as c:
            rows = c.execute("SELECT * FROM events WHERE aid=? AND id>? ORDER BY id", (aid, after)).fetchall()
        return [{"id": r["id"], "ts": r["ts"], "stage": r["stage"], "message": r["message"],
                 "data": json.loads(r["data"] or "{}")} for r in rows]

    @staticmethod
    def _row(r) -> dict:
        d = dict(r)
        for k in JSON_COLS:
            if d.get(k):
                try:
                    d[k] = json.loads(d[k])
                except (TypeError, ValueError):
                    pass
        return d
