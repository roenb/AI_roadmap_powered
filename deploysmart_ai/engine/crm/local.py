"""DS_BOOKING=routing: DeploySmart runs rep calendars itself (for HubSpot, Salesforce, Pipedrive, Zoho, Dynamics or no
CRM). Same routing document, slot engine and token rules as the bridge; busy time from Google / Microsoft 365 plus
DeploySmart's own bookings. The meeting is then written to the CRM through the outbox, owned by the rep's CRM user.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Tuple

from . import calendars, routing
from .http import CRMError
from .slots import UTC, choose_rep, free_starts, iso, local_day, merge, parse_utc

TOKEN_TTL_S = 6 * 3600


class Local:
    def __init__(self, data_dir: Path, key: str):
        self.dir = Path(data_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.routing_file = self.dir / "routing.json"
        self.db = self.dir / "bookings.db"
        self._key = hashlib.sha256(("slot|" + key).encode()).digest()
        self._lock = threading.Lock()
        with self._c() as c:
            c.execute("CREATE TABLE IF NOT EXISTS bookings (id TEXT PRIMARY KEY, slot_key TEXT UNIQUE, rep_id TEXT, start_ms INTEGER, "
                      "end_ms INTEGER, topic TEXT, status TEXT, aid TEXT, email_hash TEXT, created REAL)")

    def _c(self):
        c = sqlite3.connect(self.db, timeout=30)
        c.row_factory = sqlite3.Row
        return c

    # routing (versioned JSON file)
    def load(self) -> Tuple[dict, int]:
        if not self.routing_file.exists():
            return {"defaults": dict(routing.DEFAULTS), "reps": []}, 0
        d = json.loads(self.routing_file.read_text(encoding="utf-8"))
        return d["routing"], int(d["version"])

    def save(self, doc: dict, base_version: int) -> Tuple[dict, int]:
        norm = routing.validate(doc)
        with self._lock:
            _, v = self.load()
            if int(base_version) != v:
                raise CRMError(f"routing changed meanwhile (current version {v})", 409, False)
            tmp = self.routing_file.with_suffix(".tmp")
            tmp.write_text(json.dumps({"routing": norm, "version": v + 1}, indent=1), encoding="utf-8")
            tmp.replace(self.routing_file)
        return norm, v + 1

    # tokens
    def _b64(self, b: bytes) -> str:
        return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

    def token(self, start: datetime, dur: int, topic: str, lang: str) -> str:
        body = self._b64(json.dumps({"s": iso(start), "d": dur, "t": topic, "l": lang, "x": int(time.time() + TOKEN_TTL_S)}).encode())
        return body + "." + self._b64(hmac.new(self._key, body.encode(), hashlib.sha256).digest()[:18])

    def read(self, token: str) -> dict:
        try:
            body, sig = token.split(".", 1)
            assert hmac.compare_digest(self._b64(hmac.new(self._key, body.encode(), hashlib.sha256).digest()[:18]), sig)
            d = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        except Exception:  # noqa: BLE001
            raise CRMError("invalid slot token", 400, False)
        if d["x"] < time.time():
            raise CRMError("this time offer has expired - please pick a slot again", 410, False)
        return {"start": parse_utc(d["s"]), "duration": d["d"], "topic": d["t"], "lang": d["l"]}

    # availability
    def _own_busy(self, rep_id: str, a: datetime, b: datetime) -> List[tuple]:
        with self._c() as c:
            rows = c.execute("SELECT start_ms, end_ms FROM bookings WHERE status='booked' AND rep_id=? AND end_ms>? AND start_ms<?",
                             (rep_id, int(a.timestamp() * 1000), int(b.timestamp() * 1000))).fetchall()
        return [(datetime.fromtimestamp(r[0] / 1000, UTC), datetime.fromtimestamp(r[1] / 1000, UTC)) for r in rows]

    def _counts(self, reps, a, b) -> dict:
        out = {}
        with self._c() as c:
            for r in reps:
                rh = routing.rep_hours(r)
                for (s_ms,) in c.execute("SELECT start_ms FROM bookings WHERE status='booked' AND rep_id=? AND start_ms>=? AND start_ms<?",
                                         (r["id"], int((a - timedelta(days=1)).timestamp() * 1000), int((b + timedelta(days=1)).timestamp() * 1000))):
                    k = (r["id"], local_day(rh, datetime.fromtimestamp(s_ms / 1000, UTC)))
                    out[k] = out.get(k, 0) + 1
        return out

    def _free(self, r: dict, d: dict, win, now, counts, cache: bool) -> List[datetime]:
        busy = calendars.busy_for(r, win[0] - timedelta(hours=2), win[1] + timedelta(hours=2), use_cache=cache)
        busy += self._own_busy(r["id"], win[0] - timedelta(hours=2), win[1] + timedelta(hours=2))
        per_day = {dd: n for (rid, dd), n in counts.items() if rid == r["id"]}
        return free_starts(routing.rep_hours(r), busy, win, duration_min=d["duration_min"], step_min=d["step_min"],
                           buffer_min=d["buffer_min"], notice_min=d["notice_hours"] * 60, horizon_days=d["horizon_days"],
                           now=now, booked_per_day=per_day)

    def slots(self, topic: str, lang: str) -> dict:
        doc, v = self.load()
        d, now = doc["defaults"], datetime.now(UTC)
        win = (now, now + timedelta(days=d["horizon_days"]))
        reps = routing.eligible(doc, topic, lang)
        counts, per, bad = self._counts(reps, *win), {}, 0
        for r in reps:
            try:
                per[r["id"]] = self._free(r, d, win, now, counts, True)
            except calendars.CalendarError:
                bad += 1
        m = merge(per)
        return {"slots": [{"start": iso(s), "end": iso(s + timedelta(minutes=d["duration_min"])),
                           "token": self.token(s, d["duration_min"], topic, lang)} for s in list(m)[:200]],
                "duration_min": d["duration_min"], "reps_considered": len(reps), "reps_unavailable": bad, "routing_version": v}

    def book(self, token: str, email: str, aid: str) -> dict:
        t = self.read(token)
        doc, _ = self.load()
        d, now = doc["defaults"], datetime.now(UTC)
        start = t["start"]
        end = start + timedelta(minutes=t["duration"])
        reps = routing.eligible(doc, t["topic"], t["lang"])
        with self._lock:
            counts = self._counts(reps, start, end)
            free = []
            for r in reps:
                try:
                    if start in self._free(r, d, (start, end), now, counts, False):
                        free.append(r)
                except calendars.CalendarError:
                    pass
            for rid in choose_rep([routing.rep_hours(r) for r in free], start, counts):
                bid = "lb_" + uuid.uuid4().hex[:20]
                try:
                    with self._c() as c:
                        c.execute("INSERT INTO bookings VALUES (?,?,?,?,?,?,?,?,?,?)", (bid, f"{rid}|{iso(start)}", rid, int(start.timestamp() * 1000),
                                  int(end.timestamp() * 1000), t["topic"], "booked", aid, hashlib.sha256(email.lower().encode()).hexdigest(), time.time()))
                except sqlite3.IntegrityError:
                    continue
                rep = routing.by_id(doc)[rid]
                return {"booking_id": bid, "start": iso(start), "end": iso(end), "rep": {"display_name": rep["display_name"]},
                        "rep_id": rid, "owner": rep["crm_user_id"]}
        raise CRMError("this time was just taken - please pick another slot", 409, False)

    def cancel(self, booking_id: str) -> Optional[dict]:
        with self._lock, self._c() as c:
            r = c.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
            if not r or r["status"] != "booked":
                return None
            c.execute("UPDATE bookings SET status='cancelled', slot_key=NULL WHERE id=?", (booking_id,))
        return dict(r)

    def erase(self, email: str) -> int:
        with self._lock, self._c() as c:
            return c.execute("DELETE FROM bookings WHERE email_hash=?", (hashlib.sha256(email.lower().encode()).hexdigest(),)).rowcount
