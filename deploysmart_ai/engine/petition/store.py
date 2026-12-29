"""SQLite store of the petition. Data minimisation is built in:
- the email address is deleted when a signature is confirmed, unless the person asked for updates;
  a keyed hash (HMAC) stays behind so one address counts once per maker;
- no IP address, browser string or other tracking data is stored;
- signatures that are never confirmed are deleted after `pending_days`;
- the ledger is a hash chain of actions with no names, addresses or notes in it."""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import time
from pathlib import Path

from . import core

SCHEMA = """
CREATE TABLE IF NOT EXISTS signatures(
  id TEXT PRIMARY KEY, oem TEXT NOT NULL, status TEXT NOT NULL, created REAL NOT NULL, confirmed REAL,
  person TEXT NOT NULL, email TEXT, token TEXT UNIQUE, withdraw TEXT UNIQUE, name TEXT, place TEXT, country TEXT, role TEXT,
  concerns TEXT, suggest TEXT NOT NULL DEFAULT '[]', other TEXT, note TEXT, lang TEXT, share INTEGER NOT NULL, updates INTEGER NOT NULL, text_sha TEXT NOT NULL, consent TEXT NOT NULL,
  delivered REAL);
CREATE UNIQUE INDEX IF NOT EXISTS one_per_person ON signatures(oem, person);
CREATE TABLE IF NOT EXISTS oem_admin(id TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS suggestions(id TEXT PRIMARY KEY, created REAL, brand TEXT, website TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ledger(seq INTEGER PRIMARY KEY, ts REAL NOT NULL, action TEXT NOT NULL, ref TEXT NOT NULL, prev TEXT NOT NULL, self TEXT NOT NULL);
"""
# signing starts closed: an operator must first enter who is responsible, a privacy notice and working email
DEFAULTS = {"enabled": True, "signing": False, "ai_helper": False, "home_section": True, "min_age": 16, "show_count_from": 25,
            "operator": "", "privacy_url": "", "contact_email": "", "pending_days": 7,
            "send_from": 100, "auto_send": False}


class Taken(Exception):
    pass


def _h(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


class Store:
    def __init__(self, data_dir: Path):
        self.dir = Path(data_dir) / "petition"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path, self.lock = self.dir / "petition.db", threading.Lock()
        kf = self.dir / "hmac.key"
        if not kf.exists():
            kf.write_text(secrets.token_hex(32))
            kf.chmod(0o600)
        self.key = kf.read_text().strip().encode()
        with self._c() as c:
            c.executescript(SCHEMA)
            have = {r[1] for r in c.execute("PRAGMA table_info(signatures)")}
            for col, typ in (("suggest", "TEXT NOT NULL DEFAULT '[]'"), ("other", "TEXT")):              # databases made before suggestions existed
                if col not in have:
                    c.execute(f"ALTER TABLE signatures ADD COLUMN {col} {typ}")

    def _c(self):
        c = sqlite3.connect(self.path, timeout=30)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA secure_delete=ON")
        return c

    # ------------------------------------------------------------------ settings
    def settings(self) -> dict:
        with self._c() as c:
            have = {r["k"]: json.loads(r["v"]) for r in c.execute("SELECT * FROM settings")}
        return {**DEFAULTS, **{k: v for k, v in have.items() if k in DEFAULTS}}

    def save_settings(self, d: dict) -> dict:
        cur = self.settings()
        for k, v in d.items():
            if k not in DEFAULTS:
                raise core.Invalid(f"unknown setting: {k}")
            want = type(DEFAULTS[k])
            if want is not type(v):
                raise core.Invalid(f"{k} must be {want.__name__}")
            cur[k] = core.clean(v, 400) if want is str else v
        if not 13 <= cur["min_age"] <= 21 or not 1 <= cur["pending_days"] <= 30 or not 1 <= cur["show_count_from"] <= 100000 or not 10 <= cur["send_from"] <= 100000:
            raise core.Invalid("min_age 13-21, pending_days 1-30, show_count_from 1-100000, send_from 10-100000")
        if cur["privacy_url"] and not cur["privacy_url"].startswith(("https://", "/")):
            raise core.Invalid("privacy_url must start with https:// or /")
        if cur["signing"] and not (cur["operator"] and cur["privacy_url"] and core.EMAIL.match(cur["contact_email"])):
            raise core.Invalid("before signing can open, enter the responsible operator, a privacy notice and a contact email")
        with self.lock, self._c() as c:
            c.executemany("INSERT INTO settings VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", [(k, json.dumps(v)) for k, v in cur.items()])
            self._log(c, "settings", ",".join(sorted(d)))
        return cur

    # ------------------------------------------------------------------ makers
    def oems(self, admin: bool = False) -> list[dict]:
        with self._c() as c:
            over = {r["id"]: json.loads(r["data"]) for r in c.execute("SELECT * FROM oem_admin")}
            n = {r["oem"]: r["n"] for r in c.execute("SELECT oem, COUNT(*) n FROM signatures WHERE status='confirmed' GROUP BY oem")}
        cfg = self.settings()
        out, floor = [], cfg["show_count_from"]
        for o in [*core.base_oems(), *(v["custom"] for v in over.values() if v.get("custom"))]:
            a = over.get(o["id"], {})
            if not admin and a.get("hidden"):
                continue
            x = {k: o.get(k, "") for k in ("id", "category", "brand", "country", "website", "platform")}
            cnt = n.get(o["id"], 0)
            if admin:
                x.update(planes=o.get("planes", ""), domain_checked=o.get("domain_checked", ""), confirmed=cnt, hidden=bool(a.get("hidden")),
                         contact=a.get("contact", ""), contact_source=a.get("contact_source", ""), contact_verified=a.get("contact_verified", ""),
                         delivered=a.get("delivered", []), last_error=a.get("last_error", ""), due=self._due(cnt, a, cfg["send_from"]))
            else:
                x["count"] = cnt if cnt >= floor else 0
            out.append(x)
        return out

    @staticmethod
    def _due(confirmed: int, a: dict, step: int) -> bool:
        """The first delivery is due at `send_from` signatures, each later one after another `send_from`."""
        done = max([x["signatures"] for x in a.get("delivered", [])] or [0])
        return confirmed >= done + step

    def claim(self, oid: str, how: str) -> dict | None:
        """Reserve one delivery before anything is sent, so two confirmations at the same moment can't send twice."""
        step = self.settings()["send_from"]
        with self.lock, self._c() as c:
            r = c.execute("SELECT data FROM oem_admin WHERE id=?", (oid,)).fetchone()
            cur = json.loads(r["data"]) if r else {}
            n = c.execute("SELECT COUNT(*) FROM signatures WHERE oem=? AND status='confirmed'", (oid,)).fetchone()[0]
            if cur.get("hidden") or not cur.get("contact_verified") or not core.EMAIL.match(cur.get("contact", "")) or not self._due(n, cur, step):
                return None
            d = {"date": time.strftime("%Y-%m-%d"), "signatures": n, "how": how, "id": secrets.token_hex(6)}
            cur.setdefault("delivered", []).append(d)
            cur["last_error"] = ""
            c.execute("UPDATE oem_admin SET data=? WHERE id=?", (json.dumps(cur), oid))
            self._log(c, "delivery_started", f"{oid}:{d['id']}")
        return d

    def unclaim(self, oid: str, did: str, why: str) -> None:
        with self.lock, self._c() as c:
            cur = json.loads(c.execute("SELECT data FROM oem_admin WHERE id=?", (oid,)).fetchone()["data"])
            cur["delivered"] = [x for x in cur["delivered"] if x.get("id") != did]
            cur["last_error"] = why[:200]
            c.execute("UPDATE oem_admin SET data=? WHERE id=?", (json.dumps(cur), oid))
            self._log(c, "delivery_failed", f"{oid}:{did}")

    def oem(self, oid: str, admin: bool = False) -> dict:
        x = next((o for o in self.oems(admin) if o["id"] == oid), None)
        if not x:
            raise KeyError(oid)
        return x

    def update_oem(self, oid: str, d: dict) -> dict:
        self.oem(oid, True)
        with self.lock, self._c() as c:
            r = c.execute("SELECT data FROM oem_admin WHERE id=?", (oid,)).fetchone()
            cur = json.loads(r["data"]) if r else {}
            if "hidden" in d:
                cur["hidden"] = bool(d["hidden"])
            for k, n in (("contact", 300), ("contact_source", 300)):
                if k in d:
                    cur[k] = core.clean(d[k], n)
                    cur["contact_verified"] = ""                                 # any change needs a new check
            if d.get("verify"):
                if not cur.get("contact") or not str(cur.get("contact_source", "")).startswith("https://"):
                    raise core.Invalid("enter the contact and the https:// page where you found it")
                cur["contact_verified"] = time.strftime("%Y-%m-%d")
            if d.get("delivered"):
                cur.setdefault("delivered", []).append(d["delivered"])
            c.execute("INSERT INTO oem_admin VALUES(?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data", (oid, json.dumps(cur)))
            self._log(c, "maker_updated", oid)
        return self.oem(oid, True)

    def suggest(self, brand: str, website: str) -> None:
        with self.lock, self._c() as c:
            if c.execute("SELECT COUNT(*) FROM suggestions WHERE status='new'").fetchone()[0] < 2000:
                c.execute("INSERT INTO suggestions VALUES(?,?,?,?,'new')", (secrets.token_hex(6), time.time(), brand, website))

    def suggestions(self) -> list[dict]:
        with self._c() as c:
            return [dict(r) for r in c.execute("SELECT * FROM suggestions WHERE status='new' ORDER BY created DESC LIMIT 500")]

    def decide_suggestion(self, sid: str, accept: bool, category: str = "") -> dict:
        from .build_oems import slug
        with self.lock, self._c() as c:
            r = c.execute("SELECT * FROM suggestions WHERE id=? AND status='new'", (sid,)).fetchone()
            if not r:
                raise KeyError(sid)
            if accept:
                if category not in core.content()["categories"]:
                    raise core.Invalid("choose a category")
                oid = slug(r["brand"])
                if not oid or any(o["id"] == oid for o in core.base_oems()) or c.execute("SELECT 1 FROM oem_admin WHERE id=?", (oid,)).fetchone():
                    raise core.Invalid("this maker is already listed")
                c.execute("INSERT INTO oem_admin VALUES(?,?)", (oid, json.dumps({"custom": {"id": oid, "category": category, "brand": r["brand"],
                                                                                          "country": "", "website": r["website"], "platform": ""}})))
                self._log(c, "maker_added", oid)
            c.execute("UPDATE suggestions SET status=? WHERE id=?", ("accepted" if accept else "rejected", sid))
        return {"ok": True}

    # ------------------------------------------------------------------ signatures
    def person(self, email: str) -> str:
        return hmac.new(self.key, email.strip().lower().encode(), hashlib.sha256).hexdigest()

    def sign(self, oem: dict, ch: dict, email: str, share: bool, updates: bool, consent: dict) -> str | None:
        """Creates or renews a pending signature. None when this address already signed: the caller answers the same either way."""
        self.purge()
        tok, sid, p = secrets.token_urlsafe(24), secrets.token_hex(8), self.person(email)
        with self.lock, self._c() as c:
            r = c.execute("SELECT id, status FROM signatures WHERE oem=? AND person=?", (oem["id"], p)).fetchone()
            if r and r["status"] == "confirmed":
                return None
            if r:
                c.execute("DELETE FROM signatures WHERE id=?", (r["id"],))
            c.execute("INSERT INTO signatures(id,oem,status,created,person,email,token,name,place,country,role,concerns,suggest,other,note,lang,share,updates,"
                      "text_sha,consent) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (sid, oem["id"], "pending", time.time(), p, email, _h(tok), ch["name"], ch["place"], ch["country"], ch["role"],
                       json.dumps(ch["concerns"]), json.dumps(ch["suggest"]), ch["other"], ch["note"], ch["lang"], int(share), int(updates),
                       core.petition_text(oem, ch["lang"])["sha256"], json.dumps(consent)))
        return tok

    def confirm(self, tok: str) -> dict:
        self.purge()
        w = secrets.token_urlsafe(24)
        with self.lock, self._c() as c:
            r = c.execute("SELECT * FROM signatures WHERE token=? AND status='pending'", (_h(tok),)).fetchone()
            if not r:
                raise KeyError("token")
            c.execute("UPDATE signatures SET status='confirmed', confirmed=?, token=NULL, withdraw=?, email=CASE WHEN updates=1 THEN email END WHERE id=?",
                      (time.time(), _h(w), r["id"]))
            self._log(c, "confirmed", r["id"])
        return {"oem": r["oem"], "email": r["email"], "withdraw": w, "lang": r["lang"]}

    def withdraw(self, tok: str) -> None:
        with self.lock, self._c() as c:
            r = c.execute("SELECT id FROM signatures WHERE withdraw=? OR token=?", (_h(tok), _h(tok))).fetchone()
            if not r:
                raise KeyError("token")
            c.execute("DELETE FROM signatures WHERE id=?", (r["id"],))
            self._log(c, "withdrawn", r["id"])

    def erase(self, email: str) -> int:
        with self.lock, self._c() as c:
            ids = [r["id"] for r in c.execute("SELECT id FROM signatures WHERE person=?", (self.person(email),))]
            c.executemany("DELETE FROM signatures WHERE id=?", [(i,) for i in ids])
            for i in ids:
                self._log(c, "erased", i)
        return len(ids)

    def purge(self) -> None:
        with self.lock, self._c() as c:
            c.execute("DELETE FROM signatures WHERE status='pending' AND created<?", (time.time() - self_days(self, c) * 86400,))

    def confirmed(self, oid: str) -> list[dict]:
        with self._c() as c:
            return [{**dict(r), "concerns": json.loads(r["concerns"]), "suggest": json.loads(r["suggest"])} for r in
                    c.execute("SELECT * FROM signatures WHERE oem=? AND status='confirmed' ORDER BY confirmed", (oid,))]

    def totals(self) -> dict:
        with self._c() as c:
            return {r["status"]: r["n"] for r in c.execute("SELECT status, COUNT(*) n FROM signatures GROUP BY status")}

    # ------------------------------------------------------------------ ledger
    @staticmethod
    def _log(c, action: str, ref: str) -> None:
        r = c.execute("SELECT seq, self FROM ledger ORDER BY seq DESC LIMIT 1").fetchone()
        seq, prev, ts = (r["seq"] + 1, r["self"], time.time()) if r else (1, "0" * 64, time.time())
        c.execute("INSERT INTO ledger VALUES(?,?,?,?,?,?)", (seq, ts, action, ref, prev, _h(json.dumps([seq, ts, action, ref, prev]))))

    def log(self, action: str, ref: str) -> None:
        with self.lock, self._c() as c:
            self._log(c, action, ref)

    def verify_ledger(self) -> dict:
        prev, n = "0" * 64, 0
        with self._c() as c:
            for r in c.execute("SELECT * FROM ledger ORDER BY seq"):
                n += 1
                if r["seq"] != n or r["prev"] != prev or r["self"] != _h(json.dumps([r["seq"], r["ts"], r["action"], r["ref"], r["prev"]])):
                    return {"ok": False, "entries": n, "broken_at": r["seq"]}
                prev = r["self"]
        return {"ok": True, "entries": n, "head": prev}


def self_days(st: Store, c) -> int:
    r = c.execute("SELECT v FROM settings WHERE k='pending_days'").fetchone()
    return json.loads(r["v"]) if r else DEFAULTS["pending_days"]
