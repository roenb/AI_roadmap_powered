"""FS-RMA-001 consultant platform storage: engagements, users, members, magic links, append-only responses, evidence,
review states, overrides, narrative, immutable versions, hash-chained audit, residency, retention and erasure.

One data-access layer: every engagement read or write goes through Engagements.scoped(eid, actor), which checks the
actor's role on that engagement (RBAC matrix below) and the residency of the engagement before returning a handle.
Engagement data lives in its own SQLite file under the storage root of its residency region, so cross-region
reads are impossible from an instance that does not serve that region (R7 lock residency).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import socket
import sqlite3
import struct
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar

CLIENT_IP: ContextVar[str] = ContextVar("rma_client_ip", default="")   # set per request; recorded on every audit event
from datetime import datetime, timezone
from pathlib import Path

ROLES = ("lead", "consultant", "client_admin", "reviewer", "respondent", "executive")
# action -> engagement roles allowed (global admins may do everything; FR-3.1.4)
PERMS = {
    "view": {"lead", "consultant", "client_admin", "reviewer"},
    "edit_scope": {"lead", "consultant"},
    "assign": {"lead", "consultant", "client_admin"},
    "respond": {"lead", "consultant", "client_admin", "respondent"},
    "review": {"lead", "consultant", "reviewer"},
    "override": {"lead", "consultant"},
    "compute": {"lead", "consultant"},
    "export": {"lead", "consultant", "client_admin"},
    "view_report": {"lead", "consultant", "client_admin", "reviewer", "executive"},
    "evidence_upload": {"lead", "consultant", "client_admin", "respondent"},
    "evidence_review": {"lead", "consultant", "reviewer"},
    "narrative": {"lead", "consultant"},
    "narrative_approve": {"lead"},
    "audit": {"lead"},
    "erase": {"lead"},
}
Q_STATUS = ("draft", "submitted", "under_review", "approved", "rejected", "clarification")
EVIDENCE_EXT = {".pdf", ".docx", ".xlsx", ".png", ".jpg", ".jpeg"}
EVIDENCE_MAX = 25 * 1024 * 1024
LINK_TTL = 72 * 3600


class Forbidden(Exception):
    pass


class NotFound(Exception):
    pass


class Invalid(Exception):
    pass


class TooMany(Exception):
    pass


LOGIN_WINDOW, LOGIN_MAX = 15 * 60, 5                       # R9 lock login-throttle


def now() -> float:
    return time.time()


def iso(ts: float | None = None) -> str:
    return datetime.fromtimestamp(ts or now(), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def canon(x) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha(s: str | bytes) -> str:
    return hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()


# ------------------------------------------------------------------ passwords and sessions
def hash_pw(pw: str) -> str:
    salt = os.urandom(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(h).decode()


def check_pw(pw: str, stored: str) -> bool:
    try:
        _, s, h = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=base64.b64decode(s), n=2 ** 14, r=8, p=1, dklen=32)
        return hmac.compare_digest(got, base64.b64decode(h))
    except Exception:  # noqa: BLE001
        return False


INDEX_SCHEMA = """
CREATE TABLE IF NOT EXISTS users(email TEXT PRIMARY KEY, name TEXT, role TEXT, pw TEXT, active INTEGER DEFAULT 1, created REAL);
CREATE TABLE IF NOT EXISTS engagements(id TEXT PRIMARY KEY, seq INTEGER, client TEXT, sector TEXT, kind TEXT, owner TEXT,
  start TEXT, target TEXT, confidentiality TEXT, residency TEXT, status TEXT, created REAL, retention_until REAL,
  legal_hold INTEGER DEFAULT 0, ai_opt_out INTEGER DEFAULT 0, prior TEXT, erased REAL);
CREATE TABLE IF NOT EXISTS members(eid TEXT, email TEXT, role TEXT, sections TEXT, added REAL, PRIMARY KEY(eid, email, role));
CREATE TABLE IF NOT EXISTS links(hash TEXT PRIMARY KEY, eid TEXT, email TEXT, role TEXT, purpose TEXT, expires REAL,
  revoked INTEGER DEFAULT 0, created REAL);
CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, eid TEXT, actor TEXT, action TEXT,
  object TEXT, before TEXT, after TEXT, ip TEXT, prev TEXT, hash TEXT);
"""
ENG_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS responses(qid TEXT, version INTEGER, level REAL, na INTEGER, rationale TEXT, actor TEXT, at REAL,
  converted INTEGER DEFAULT 0, PRIMARY KEY(qid, version));
CREATE TABLE IF NOT EXISTS qstatus(qid TEXT, seq INTEGER, status TEXT, comment TEXT, actor TEXT, at REAL, PRIMARY KEY(qid, seq));
CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY, qid TEXT, name TEXT, sha256 TEXT, size INTEGER, path TEXT,
  scan TEXT, scan_detail TEXT, review TEXT, reviewer TEXT, response_version INTEGER, actor TEXT, at REAL);
CREATE TABLE IF NOT EXISTS overrides(id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, key TEXT, value TEXT, rationale TEXT,
  actor TEXT, at REAL, active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS narrative(section TEXT, seq INTEGER, text TEXT, ai_drafted INTEGER, approved_by TEXT, actor TEXT,
  at REAL, PRIMARY KEY(section, seq));
CREATE TABLE IF NOT EXISTS versions(n INTEGER PRIMARY KEY, created REAL, actor TEXT, scope TEXT, fingerprint TEXT, result TEXT);
"""


class Platform:
    """Index database (users, engagements, members, links, audit) plus per-engagement databases per residency root."""

    def __init__(self, data_dir: Path, residency_roots: dict[str, Path] | None = None, region: str | None = None,
                 clamd: str | None = None, retention_days: int = 365 * 3, notify=None):
        self.dir = Path(data_dir) / "rma"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.roots = {k.upper(): Path(v) for k, v in (residency_roots or {}).items()} or {"EU": self.dir / "eu"}
        self.region = (region or next(iter(self.roots))).upper()
        self.clamd = clamd
        self.retention_days = retention_days
        self.notify = notify or (lambda to, subject, body, ref: {"sent": False, "smtp": "no mailer"})
        self._lock = threading.RLock()
        self.db = self.dir / "index.db"
        with self._c() as c:
            c.executescript(INDEX_SCHEMA)
            cols = {r["name"] for r in c.execute("PRAGMA table_info(users)")}
            if "nbf" not in cols:                                # sessions issued before nbf are void (R9)
                c.execute("ALTER TABLE users ADD COLUMN nbf REAL DEFAULT 0")
            if "ai_cloud_ok" not in {r["name"] for r in c.execute("PRAGMA table_info(engagements)")}:
                c.execute("ALTER TABLE engagements ADD COLUMN ai_cloud_ok INTEGER DEFAULT 0")   # R10 assistant-routing
        key = self.dir / "session.key"
        if not key.is_file():
            key.write_bytes(os.urandom(32))
            try:
                key.chmod(0o600)
            except OSError:
                pass
        self._key = key.read_bytes()

    @contextmanager
    def _c(self, path: Path | None = None):
        con = sqlite3.connect(str(path or self.db), timeout=30)
        con.row_factory = sqlite3.Row
        try:
            with con:
                yield con
        finally:
            con.close()

    # -------------------------------------------------------------- audit (FR-3.17.1, hash chain)
    def audit(self, actor: str, action: str, obj: str = "", eid: str = "", before=None, after=None, ip: str = "") -> str:
        ip = ip or CLIENT_IP.get()
        with self._lock, self._c() as c:
            row = c.execute("SELECT hash FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
            prev = row["hash"] if row else "0" * 64
            ts = now()
            ev = {"ts": ts, "eid": eid, "actor": actor, "action": action, "object": obj,
                  "before": before, "after": after, "ip": ip}
            h = sha(prev + canon(ev))
            c.execute("INSERT INTO audit(ts,eid,actor,action,object,before,after,ip,prev,hash) VALUES(?,?,?,?,?,?,?,?,?,?)",
                      (ts, eid, actor, action, obj, canon(before), canon(after), ip, prev, h))
            return h

    def audit_rows(self, eid: str | None = None, action: str | None = None, actor: str | None = None, limit: int = 1000) -> list:
        q, args = "SELECT * FROM audit WHERE 1=1", []
        for col, v in (("eid", eid), ("action", action), ("actor", actor)):
            if v:
                q += f" AND {col}=?"; args.append(v)
        with self._c() as c:
            rows = c.execute(q + " ORDER BY seq LIMIT ?", (*args, limit)).fetchall()
        return [{**dict(r), "before": json.loads(r["before"]), "after": json.loads(r["after"]), "at": iso(r["ts"])} for r in rows]

    def audit_csv(self, eid: str | None = None) -> bytes:
        import csv
        import io
        buf = io.StringIO(); w = csv.writer(buf)
        w.writerow(["seq", "at", "engagement", "actor", "action", "object", "before", "after", "ip", "hash"])
        for r in self.audit_rows(eid=eid, limit=1_000_000):
            from .exports import safe_cell
            w.writerow([safe_cell(str(x)) for x in (r["seq"], r["at"], r["eid"], r["actor"], r["action"], r["object"], canon(r["before"]),
                                                     canon(r["after"]), r["ip"], r["hash"])])
        return ("\ufeff" + buf.getvalue()).encode("utf-8")

    def prune_audit(self, older_than_days: int, actor: str) -> dict:
        """FR-3.17.1 retention: rows older than the cut-off move to an archive file (kept, hash-checked); the chain
        continues from a recorded checkpoint so verify_audit still proves the remaining log."""
        cut = now() - 86400 * max(1, int(older_than_days))
        with self._lock, self._c() as c:
            held = [r["id"] for r in c.execute("SELECT id FROM engagements WHERE legal_hold=1")]
            first_held = c.execute(f"SELECT MIN(seq) FROM audit WHERE eid IN ({','.join('?' * len(held))})", held).fetchone()[0] if held else None
            # the chain is linear: archive only the prefix before the first row of an engagement on legal hold
            q = "SELECT * FROM audit WHERE ts < ?" + (" AND seq < ?" if first_held else "") + " ORDER BY seq"
            rows = c.execute(q, (cut, first_held) if first_held else (cut,)).fetchall()
            if not rows:
                return {"archived": 0}
            arch = self.dir / f"audit_archive_{int(now())}.jsonl"
            arch.write_text("".join(canon(dict(r)) + "\n" for r in rows), encoding="utf-8")
            c.execute("CREATE TABLE IF NOT EXISTS audit_checkpoint(at REAL, last_seq INTEGER, last_hash TEXT, archive TEXT, archive_sha TEXT)")
            c.execute("INSERT INTO audit_checkpoint VALUES(?,?,?,?,?)", (now(), rows[-1]["seq"], rows[-1]["hash"], arch.name, sha(arch.read_bytes())))
            c.execute("DELETE FROM audit WHERE seq <= ?", (rows[-1]["seq"],))
        self.audit(actor, "audit.prune", arch.name, after={"archived": len(rows)})
        return {"archived": len(rows), "archive": arch.name}

    def verify_audit(self) -> dict:
        prev, n = "0" * 64, 0
        with self._c() as c:
            if c.execute("SELECT name FROM sqlite_master WHERE name='audit_checkpoint'").fetchone():
                cp = c.execute("SELECT * FROM audit_checkpoint ORDER BY rowid DESC LIMIT 1").fetchone()
                if cp:
                    prev = cp["last_hash"]
            for r in c.execute("SELECT * FROM audit ORDER BY seq"):
                ev = {"ts": r["ts"], "eid": r["eid"], "actor": r["actor"], "action": r["action"], "object": r["object"],
                      "before": json.loads(r["before"]), "after": json.loads(r["after"]), "ip": r["ip"]}
                if r["prev"] != prev or sha(prev + canon(ev)) != r["hash"]:
                    return {"ok": False, "broken_at": r["seq"], "checked": n}
                prev, n = r["hash"], n + 1
        return {"ok": True, "checked": n, "head": prev}

    # -------------------------------------------------------------- users and sessions
    def create_user(self, email: str, name: str, role: str, password: str, actor: str) -> dict:
        email = email.strip().lower()
        if role not in ("admin", "consultant"):
            raise Invalid("role must be admin or consultant")
        if len(password) < 12:
            raise Invalid("password must have at least 12 characters")
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            raise Invalid("invalid email")
        with self._c() as c:
            c.execute("INSERT OR REPLACE INTO users(email,name,role,pw,active,created) VALUES(?,?,?,?,1,?)",
                      (email, name, role, hash_pw(password), now()))
        self.audit(actor, "user.create", email, after={"role": role})
        return {"email": email, "role": role}

    def login(self, email: str, password: str, ip: str = "") -> str:
        email = email.strip().lower()
        since = now() - LOGIN_WINDOW
        with self._c() as c:
            n_mail = c.execute("SELECT COUNT(*) FROM audit WHERE action='login.failed' AND object=? AND ts>?", (email, since)).fetchone()[0]
            n_ip = c.execute("SELECT COUNT(*) FROM audit WHERE action='login.failed' AND ip=? AND ip!='' AND ts>?", (ip, since)).fetchone()[0]
        if n_mail >= LOGIN_MAX or n_ip >= LOGIN_MAX:
            self.audit(email or "?", "login.throttled", email, ip=ip)
            raise TooMany("too many failed sign-ins; try again in 15 minutes")
        with self._c() as c:
            u = c.execute("SELECT * FROM users WHERE email=? AND active=1", (email,)).fetchone()
        if not u or not check_pw(password, u["pw"]):
            self.audit(email or "?", "login.failed", email, ip=ip)
            raise Forbidden("invalid credentials")
        self.audit(email, "login", email, ip=ip)
        return self.session_token(email, u["role"])

    def session_token(self, email: str, role: str, ttl: int = 8 * 3600) -> str:
        body = base64.urlsafe_b64encode(canon({"e": email, "r": role, "i": now(), "x": int(now() + ttl)}).encode()).decode()
        return body + "." + hmac.new(self._key, body.encode(), "sha256").hexdigest()

    def actor_from_session(self, token: str | None) -> dict | None:
        if not token or "." not in token:
            return None
        body, sig = token.rsplit(".", 1)
        if not hmac.compare_digest(sig, hmac.new(self._key, body.encode(), "sha256").hexdigest()):
            return None
        d = json.loads(base64.urlsafe_b64decode(body.encode()))
        if d["x"] < now():
            return None
        with self._c() as c:
            u = c.execute("SELECT role, nbf FROM users WHERE email=? AND active=1", (d["e"],)).fetchone()
        if not u or float(d.get("i", 0)) < float(u["nbf"] or 0):
            return None
        return {"email": d["e"], "role": u["role"], "kind": "user"}

    def sign_out_everywhere(self, email: str, actor: str) -> None:
        with self._c() as c:
            c.execute("UPDATE users SET nbf=? WHERE email=?", (now(), email.lower()))
        self.audit(actor, "sessions.revoke", email.lower())

    # -------------------------------------------------------------- magic links (72 h, single purpose, hashed)
    def create_link(self, eid: str, email: str, role: str, actor: dict, purpose: str = "respond") -> str:
        if role not in ("respondent", "executive", "reviewer", "client_admin"):
            raise Invalid("links are for respondents, reviewers, client admins and executives")
        self.scoped(eid, actor, "assign")
        tok = secrets.token_urlsafe(32)
        with self._c() as c:
            c.execute("INSERT INTO links(hash,eid,email,role,purpose,expires,created) VALUES(?,?,?,?,?,?,?)",
                      (sha(tok), eid, email.lower(), role, purpose, now() + LINK_TTL, now()))
        self.audit(actor["email"], "link.create", email.lower(), eid, after={"role": role, "purpose": purpose})
        return tok

    def invite(self, eid: str, email: str, role: str, url: str, sections: list) -> dict:
        e = self.engagement(eid)
        what = "the report" if role == "executive" else ("your questions (" + ", ".join(sections) + ")" if sections else "the assessment")
        body = (f"Hello,\n\nYou have been invited to the risk maturity assessment for {e['client']} ({eid}) as {role}.\n"
                f"Open {what} here (valid 72 hours, personal - do not forward):\n{url}\n\nDeploySmart")
        res = self.notify(email, f"{e['client']}: risk maturity assessment ({role})", body, f"rma-invite-{eid}")
        self.audit("system", "notify.invite", email.lower(), eid, after={"sent": res.get("sent"), "smtp": res.get("smtp")})
        return res

    def actor_from_link(self, token: str | None) -> dict | None:
        if not token:
            return None
        with self._c() as c:
            r = c.execute("SELECT * FROM links WHERE hash=?", (sha(token),)).fetchone()
        if not r or r["revoked"] or r["expires"] < now():
            return None
        with self._c() as c:
            m = c.execute("SELECT 1 FROM members WHERE eid=? AND email=? AND role=?", (r["eid"], r["email"], r["role"])).fetchone()
        if not m:
            return None                                       # membership revoked -> link dead immediately
        return {"email": r["email"], "role": "link", "kind": "link", "eid": r["eid"], "link_role": r["role"], "purpose": r["purpose"]}

    def revoke_links(self, eid: str, email: str, actor: dict) -> int:
        self.scoped(eid, actor, "assign")
        with self._c() as c:
            n = c.execute("UPDATE links SET revoked=1 WHERE eid=? AND email=?", (eid, email.lower())).rowcount
        self.audit(actor["email"], "link.revoke", email.lower(), eid, after={"revoked": n})
        return n

    # -------------------------------------------------------------- engagements (FR-3.1.1)
    def create_engagement(self, actor: dict, *, client: str, sector: str, kind: str = "new", start: str = "", target: str = "",
                          confidentiality: str = "confidential", residency: str = "EU", prior: str | None = None,
                          profile: dict | None = None, scope: dict | None = None, retention_days: int | None = None) -> str:
        if actor.get("kind") != "user" or actor["role"] not in ("admin", "consultant"):
            raise Forbidden("only consultants create engagements")
        residency = residency.upper()
        if residency not in self.roots:
            raise Invalid(f"no storage root configured for residency {residency}")
        if not client.strip():
            raise Invalid("client name required")
        year = datetime.now(timezone.utc).year
        with self._lock, self._c() as c:
            seq = (c.execute("SELECT MAX(seq) FROM engagements WHERE id LIKE ?", (f"ENG-{year}-%",)).fetchone()[0] or 0) + 1
            eid = f"ENG-{year}-{seq:04d}"
            ret = now() + 86400 * (retention_days or self.retention_days)
            c.execute("INSERT INTO engagements(id,seq,client,sector,kind,owner,start,target,confidentiality,residency,status,"
                      "created,retention_until,prior) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (eid, seq, client.strip(), sector, kind, actor["email"], start, target, confidentiality, residency,
                       "open", now(), ret, prior))
            c.execute("INSERT INTO members(eid,email,role,sections,added) VALUES(?,?,?,?,?)",
                      (eid, actor["email"], "lead", "[]", now()))
        path = self._eng_path(eid, residency)
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._c(path) as c:
            c.executescript(ENG_SCHEMA)
            c.execute("INSERT INTO meta VALUES('profile',?)", (canon(profile or {}),))
            c.execute("INSERT INTO meta VALUES('scope',?)", (canon({**(scope or {}), "version": 1}),))
        self.audit(actor["email"], "engagement.create", eid, eid, after={"client": client, "residency": residency, "kind": kind})
        return eid

    def _eng_path(self, eid: str, residency: str) -> Path:
        return self.roots[residency] / eid / "engagement.db"

    def engagement(self, eid: str) -> dict:
        with self._c() as c:
            r = c.execute("SELECT * FROM engagements WHERE id=?", (eid,)).fetchone()
        if not r or r["erased"]:
            raise NotFound(eid)
        return dict(r)

    def role_of(self, eid: str, actor: dict) -> set:
        if actor.get("kind") == "user" and actor["role"] == "admin":
            return {"admin"}
        if actor.get("kind") == "link":
            return {actor["link_role"]} if actor.get("eid") == eid else set()
        with self._c() as c:
            return {r["role"] for r in c.execute("SELECT role FROM members WHERE eid=? AND email=?", (eid, actor["email"]))}

    def scoped(self, eid: str, actor: dict | None, action: str, ip: str = "") -> "Engagement":
        """The only way to reach engagement data (R7 lock one-DAL): RBAC + residency check, audit on refusal."""
        if not actor:
            raise Forbidden("login required")
        e = self.engagement(eid)
        roles = self.role_of(eid, actor)
        if "admin" not in roles and not (roles & PERMS[action]):
            self.audit(actor["email"], "access.denied", action, eid, ip=ip)
            raise Forbidden(f"{action} not allowed")
        if e["residency"] != self.region:
            self.audit(actor["email"], "residency.denied", action, eid, after={"engagement": e["residency"], "instance": self.region}, ip=ip)
            raise Forbidden(f"engagement data resides in {e['residency']}; this instance serves {self.region}")
        return Engagement(self, e, actor, roles)

    def list_for(self, actor: dict) -> list:
        with self._c() as c:
            if actor.get("kind") == "user" and actor["role"] == "admin":
                rows = c.execute("SELECT * FROM engagements WHERE erased IS NULL ORDER BY created DESC").fetchall()
            else:
                rows = c.execute("SELECT e.* FROM engagements e JOIN members m ON m.eid=e.id WHERE m.email=? AND e.erased IS NULL "
                                 "GROUP BY e.id ORDER BY e.created DESC", (actor["email"],)).fetchall()
        return [dict(r) for r in rows]

    # -------------------------------------------------------------- members (FR-3.1.4 / 3.1.5)
    def add_member(self, eid: str, email: str, role: str, sections: list, actor: dict) -> None:
        if role not in ROLES:
            raise Invalid("unknown role")
        if not re.match(r"^[^@\s=+\-@][^@\s]*@[^@\s]+\.[^@\s]+$", email.strip()) or len(email) > 254:
            raise Invalid("invalid email")
        self.scoped(eid, actor, "assign")
        with self._c() as c:
            c.execute("INSERT OR REPLACE INTO members(eid,email,role,sections,added) VALUES(?,?,?,?,?)",
                      (eid, email.lower(), role, canon(sorted(set(sections or []))), now()))
        self.audit(actor["email"], "member.assign", email.lower(), eid, after={"role": role, "sections": sections})

    def remove_member(self, eid: str, email: str, role: str, actor: dict) -> None:
        self.scoped(eid, actor, "assign")
        with self._c() as c:
            c.execute("DELETE FROM members WHERE eid=? AND email=? AND role=?", (eid, email.lower(), role))
            c.execute("UPDATE links SET revoked=1 WHERE eid=? AND email=? AND role=?", (eid, email.lower(), role))
        self.audit(actor["email"], "member.remove", email.lower(), eid, before={"role": role})

    def members(self, eid: str) -> list:
        with self._c() as c:
            return [{**dict(r), "sections": json.loads(r["sections"])} for r in c.execute("SELECT * FROM members WHERE eid=?", (eid,))]

    # -------------------------------------------------------------- retention and erasure (FR-3.17.3 / 3.17.4)
    def set_legal_hold(self, eid: str, hold: bool, actor: dict) -> None:
        self.scoped(eid, actor, "erase")
        with self._c() as c:
            c.execute("UPDATE engagements SET legal_hold=? WHERE id=?", (int(hold), eid))
        self.audit(actor["email"], "engagement.legal_hold", eid, eid, after={"legal_hold": hold})

    def set_ai_policy(self, eid: str, actor: dict, opt_out: bool | None = None, cloud_ok: bool | None = None) -> dict:
        """Lead decides per engagement: AI assistance off (FR-3.15.4 opt-out) and whether a cloud model may be used."""
        self.scoped(eid, actor, "narrative_approve")
        before = {k: self.engagement(eid)[k] for k in ("ai_opt_out", "ai_cloud_ok")}
        with self._c() as c:
            if opt_out is not None:
                c.execute("UPDATE engagements SET ai_opt_out=? WHERE id=?", (int(opt_out), eid))
            if cloud_ok is not None:
                c.execute("UPDATE engagements SET ai_cloud_ok=? WHERE id=?", (int(cloud_ok), eid))
        after = {k: self.engagement(eid)[k] for k in ("ai_opt_out", "ai_cloud_ok")}
        self.audit(actor["email"], "engagement.ai_policy", eid, eid, before, after)
        return after

    def retention_due(self) -> list:
        with self._c() as c:
            return [dict(r) for r in c.execute("SELECT id, client, retention_until, legal_hold FROM engagements "
                                               "WHERE erased IS NULL AND retention_until < ?", (now(),))]

    def sweep_retention(self, actor: dict, confirm: bool = False) -> dict:
        """FR-3.17.3: engagements past retention and not on legal hold are erased (certificates returned) once an admin
        confirms the list; without confirm the list is returned only. Engagements of other regions are left to their instance."""
        if actor.get("kind") != "user" or actor["role"] != "admin":
            raise Forbidden("admin only")
        due = [d for d in self.retention_due() if not d["legal_hold"] and self.engagement(d["id"])["residency"] == self.region]
        if not confirm:
            return {"due": due, "erased": []}
        certs = [self.erase_engagement(d["id"], actor, "retention period expired", confirm=True) for d in due]
        return {"due": due, "erased": certs}

    def erase_engagement(self, eid: str, actor: dict, reason: str, confirm: bool = False) -> dict:
        e = self.engagement(eid)
        if actor.get("kind") != "user" or (actor["role"] != "admin" and "lead" not in self.role_of(eid, actor)):
            raise Forbidden("erase not allowed")
        if e["residency"] != self.region:                      # verifier defect 4: erasure obeys residency too
            self.audit(actor["email"], "residency.denied", "erase", eid, after={"engagement": e["residency"], "instance": self.region})
            raise Forbidden(f"engagement data resides in {e['residency']}; erase it from the {e['residency']} instance")
        if e["legal_hold"]:
            self.audit(actor["email"], "erase.refused_legal_hold", eid, eid)
            raise Forbidden("engagement is under legal hold")
        if not confirm:
            raise Invalid("confirmation required")
        d = self._eng_path(eid, e["residency"]).parent
        files = sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file()) if d.is_dir() else []
        digest = sha(canon(files))
        if d.is_dir():
            shutil.rmtree(d)
        with self._c() as c:
            c.execute("DELETE FROM members WHERE eid=?", (eid,))
            c.execute("UPDATE links SET revoked=1 WHERE eid=?", (eid,))
            c.execute("UPDATE engagements SET erased=?, client='[erased]', status='erased' WHERE id=?", (now(), eid))
        cert = {"certificate": f"ERASE-{eid}-{int(now())}", "engagement": eid, "reason": reason, "erased_at": iso(),
                "by": actor["email"], "stores": ["engagement database and evidence files (" + e["residency"] + ")",
                                                 "members", "magic links", "engagement index (client name)"],
                "files_removed": len(files), "files_digest": digest,
                "kept": "hash-chained audit entries (identifiers only) for accountability"}
        cert["audit_hash"] = self.audit(actor["email"], "engagement.erase", eid, eid, after=cert)
        return cert

    def erase_person(self, email: str, actor: dict, reason: str) -> dict:
        """Right to erasure for one person across all engagements: memberships, links, actor names in responses."""
        if actor.get("kind") != "user" or actor["role"] != "admin":
            raise Forbidden("admin only")
        email = email.lower()
        pseud = "erased:" + sha(email)[:12]
        touched = []
        with self._c() as c:
            eids = [r["id"] for r in c.execute("SELECT id FROM engagements WHERE erased IS NULL")]   # also past members
            c.execute("DELETE FROM members WHERE email=?", (email,))
            c.execute("UPDATE links SET revoked=1, email=? WHERE email=?", (pseud, email))
            c.execute("UPDATE users SET active=0, name='', nbf=?, email=? WHERE email=?", (now(), pseud, email))
            c.execute("UPDATE engagements SET owner=? WHERE owner=?", (pseud, email))
        for eid in eids:
            try:
                e = self.engagement(eid)
            except NotFound:
                continue
            p = self._eng_path(eid, e["residency"])
            if p.is_file():
                with self._c(p) as c:
                    hit = 0
                    for t, col in (("responses", "actor"), ("qstatus", "actor"), ("evidence", "actor"), ("evidence", "reviewer"),
                                   ("overrides", "actor"), ("narrative", "actor"), ("narrative", "approved_by"), ("versions", "actor")):
                        hit += c.execute(f"UPDATE {t} SET {col}=? WHERE lower({col})=?", (pseud, email)).rowcount
                    for r in c.execute("SELECT n, result FROM versions").fetchall():     # stored results feed exports
                        if email in r["result"].lower():
                            c.execute("UPDATE versions SET result=? WHERE n=?", (re.sub(re.escape(email), pseud, r["result"], flags=re.I), r["n"]))
                            hit += 1
                if hit:
                    touched.append(eid)
        cert = {"certificate": f"ERASE-P-{int(now())}", "subject": pseud, "reason": reason, "erased_at": iso(), "by": actor["email"],
                "engagements": touched, "stores": ["users", "members", "magic links", "response/review/evidence/override actor fields"]}
        cert["audit_hash"] = self.audit(actor["email"], "person.erase", pseud, after=cert)
        return cert


class Engagement:
    """Handle returned by Platform.scoped(); every method acts on this engagement only."""

    def __init__(self, pf: Platform, row: dict, actor: dict, roles: set):
        self.pf, self.row, self.actor, self.roles = pf, row, actor, roles
        self.eid = row["id"]
        self.path = pf._eng_path(self.eid, row["residency"])
        self.dir = self.path.parent

    def _c(self):
        return self.pf._c(self.path)

    def can(self, action: str) -> bool:
        return "admin" in self.roles or bool(self.roles & PERMS[action])

    def need(self, action: str) -> None:
        if not self.can(action):
            self.pf.audit(self.actor["email"], "access.denied", action, self.eid)
            raise Forbidden(f"{action} not allowed")

    def log(self, action: str, obj: str = "", before=None, after=None) -> None:
        self.pf.audit(self.actor["email"], action, obj, self.eid, before, after)

    # ---- meta
    def meta(self, k: str) -> dict:
        with self._c() as c:
            r = c.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
        return json.loads(r["v"]) if r else {}

    def set_meta(self, k: str, v: dict) -> None:
        with self._c() as c:
            c.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, canon(v)))

    def set_scope(self, scope: dict) -> dict:
        """FR-3.1.2: Tier 0 mandatory, version stamp, warning if responses exist."""
        self.need("edit_scope")
        cur = self.meta("scope")
        try:
            tiers = sorted(set(int(t) for t in (scope.get("tiers") or [0, 1, 2, 3, 4])) | {0})
        except (TypeError, ValueError) as ex:
            raise Invalid("tiers must be numbers 0-4") from ex
        if any(t not in range(5) for t in tiers):
            raise Invalid("tiers must be numbers 0-4")
        new = {**scope, "tiers": tiers, "version": int(cur.get("version", 0)) + 1}
        self.set_meta("scope", new)
        self.log("scope.change", "scope", cur, new)
        with self._c() as c:
            n = c.execute("SELECT COUNT(*) FROM responses").fetchone()[0]
        return {"scope": new, "warning": "responses exist; scores will change" if n else None}

    def set_profile(self, profile: dict) -> None:
        self.need("edit_scope")
        for k, v in profile.items():                              # FR-3.2.1 free text <= 2000 characters
            if isinstance(v, str) and len(v) > 2000:
                raise Invalid(f"{k}: at most 2000 characters")
        before = self.meta("profile")
        merged = {**before, **profile}                            # R10 lock profile-merge: null deletes
        merged = {k: v for k, v in merged.items() if v is not None}
        self.set_meta("profile", merged)
        self.log("profile.change", "profile", before, merged)

    # ---- sections a link/respondent may see (FR-3.1.5)
    def allowed_sections(self) -> set | None:
        if self.roles & {"admin", "lead", "consultant", "client_admin", "reviewer"}:
            return None                                       # all
        with self.pf._c() as c:
            rows = c.execute("SELECT sections FROM members WHERE eid=? AND email=? AND role='respondent'",
                             (self.eid, self.actor["email"])).fetchall()
        out = set()
        for r in rows:
            out |= set(json.loads(r["sections"]))
        return out

    def _check_section(self, qid: str, section_of) -> None:
        allowed = self.allowed_sections()
        if allowed is not None and section_of(qid) not in allowed:
            self.log("access.denied", f"section {section_of(qid)}")
            raise Forbidden("question not in your assigned sections")

    # ---- responses (FR-3.7.1, append-only)
    def respond(self, qid: str, level, rationale: str, section_of, na: bool = False, converted: bool = False) -> int:
        self.need("respond")
        self._check_section(qid, section_of)
        if level is not None and not na:
            level = float(level)
            if not 0 <= level <= 5:
                raise Invalid("level must be 0-5")
        st = self.status(qid)
        if st in ("approved",) and not (self.roles & {"admin", "lead", "consultant"}):
            raise Forbidden("approved answers can only be changed by the consultant")
        with self._c() as c:                                  # one statement: concurrent saves cannot take the same version
            c.execute("INSERT INTO responses SELECT ?, COALESCE(MAX(version), 0) + 1, ?, ?, ?, ?, ?, ? FROM responses WHERE qid=?",
                      (qid, None if na else level, int(na), str(rationale or "")[:4000], self.actor["email"], now(), int(converted), qid))
            v = c.execute("SELECT MAX(version) FROM responses WHERE qid=?", (qid,)).fetchone()[0]
        self._set_status(qid, "draft", "")
        return v

    def answers(self, with_history: bool = False) -> dict:
        with self._c() as c:
            rows = c.execute("SELECT * FROM responses ORDER BY qid, version").fetchall()
        out: dict = {}
        for r in rows:
            d = {"level": r["level"], "na": bool(r["na"]), "rationale": r["rationale"], "version": r["version"],
                 "by": r["actor"], "at": iso(r["at"]), "converted": bool(r["converted"])}
            if with_history:
                out.setdefault(r["qid"], {"history": []})["history"].append(d)
                out[r["qid"]].update(d)
            else:
                out[r["qid"]] = d
        return out

    # ---- review workflow (FR-3.7.3)
    def status(self, qid: str) -> str:
        with self._c() as c:
            r = c.execute("SELECT status FROM qstatus WHERE qid=? ORDER BY seq DESC LIMIT 1", (qid,)).fetchone()
        return r["status"] if r else "draft"

    def statuses(self) -> dict:
        with self._c() as c:
            rows = c.execute("SELECT q.qid, q.status, q.comment FROM qstatus q JOIN (SELECT qid, MAX(seq) s FROM qstatus GROUP BY qid) m "
                             "ON m.qid=q.qid AND m.s=q.seq").fetchall()
        return {r["qid"]: {"status": r["status"], "comment": r["comment"]} for r in rows}

    def _set_status(self, qid: str, status: str, comment: str) -> None:
        with self._c() as c:
            c.execute("INSERT INTO qstatus SELECT ?, COALESCE(MAX(seq), 0) + 1, ?, ?, ?, ? FROM qstatus WHERE qid=?",
                      (qid, status, comment, self.actor["email"], now(), qid))

    def submit(self, qids: list, section_of) -> int:
        self.need("respond")
        n = 0
        for q in qids:
            self._check_section(q, section_of)
            if self.status(q) in ("draft", "rejected", "clarification"):
                self._set_status(q, "submitted", ""); n += 1
        self.log("responses.submit", f"{n} questions")
        return n

    def review(self, qid: str, decision: str, comment: str = "") -> str:
        self.need("review")
        mapping = {"start": "under_review", "approve": "approved", "reject": "rejected", "clarify": "clarification"}
        if decision not in mapping:
            raise Invalid("decision must be start, approve, reject or clarify")
        if decision in ("reject", "clarify") and len(comment.strip()) < 5:
            raise Invalid("a comment is required")
        before = self.status(qid)
        with self._c() as c:
            if not c.execute("SELECT 1 FROM responses WHERE qid=?", (qid,)).fetchone():
                raise Invalid(f"{qid} has no answer to review")
        allowed_from = {"start": ("submitted",), "approve": ("submitted", "under_review"),
                        "reject": ("submitted", "under_review"), "clarify": ("submitted", "under_review", "approved")}
        if before not in allowed_from[decision]:
            raise Invalid(f"cannot {decision} an answer in status '{before}'")
        self._set_status(qid, mapping[decision], comment)
        self.log("review." + decision, qid, {"status": before}, {"status": mapping[decision], "comment": comment})
        if decision in ("reject", "clarify"):                     # FR-3.7.3 rejection notifies the respondent
            with self._c() as c:
                r = c.execute("SELECT actor FROM responses WHERE qid=? ORDER BY version DESC LIMIT 1", (qid,)).fetchone()
            if r and "@" in (r["actor"] or ""):
                res = self.pf.notify(r["actor"], f"{self.row['client']}: question {qid} needs your attention",
                                     f"Your answer to {qid} was marked '{mapping[decision]}'.\nComment: {comment}\n\n"
                                     f"Please open your assessment link to update it.", f"rma-review-{self.eid}")
                self.log("notify.review", r["actor"], after={"sent": res.get("sent")})
        return mapping[decision]

    # ---- evidence (FR-3.7.2)
    def add_evidence(self, qid: str, name: str, data: bytes, section_of) -> dict:
        self.need("evidence_upload")
        self._check_section(qid, section_of)
        ext = Path(name).suffix.lower()
        if ext not in EVIDENCE_EXT:
            raise Invalid("accepted: PDF, DOCX, XLSX, PNG, JPG")
        if len(data) > EVIDENCE_MAX:
            raise Invalid("max 25 MB per file")
        if not _magic_ok(ext, data):
            raise Invalid("file content does not match its type")
        scan, detail = clamd_scan(self.pf.clamd, data)
        if scan == "infected":
            self.log("evidence.rejected_malware", qid, after={"name": name, "detail": detail})
            raise Invalid("file rejected by the malware scanner")
        eid = "EV-" + secrets.token_hex(6)
        (self.dir / "evidence").mkdir(exist_ok=True)
        p = self.dir / "evidence" / f"{eid}{ext}"
        p.write_bytes(data)
        with self._c() as c:
            v = c.execute("SELECT MAX(version) FROM responses WHERE qid=?", (qid,)).fetchone()[0]
            c.execute("INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                      (eid, qid, Path(name).name[:200], sha(data), len(data), str(p), scan, detail, "not_reviewed", None, v,
                       self.actor["email"], now()))
        self.log("evidence.upload", qid, after={"id": eid, "sha256": sha(data), "scan": scan})
        return {"id": eid, "scan": scan, "review": "not_reviewed"}

    def review_evidence(self, ev_id: str, state: str) -> str:
        self.need("evidence_review")
        if state not in ("accepted", "insufficient", "not_reviewed"):
            raise Invalid("state must be accepted, insufficient or not_reviewed")
        with self._c() as c:
            r = c.execute("SELECT * FROM evidence WHERE id=?", (ev_id,)).fetchone()
            if not r:
                raise NotFound(ev_id)
            if state == "accepted" and r["scan"] != "clean":                      # R7 lock: no scan, no acceptance
                raise Invalid("evidence can only be accepted after a clean malware scan (scanner not configured or not run)")
            c.execute("UPDATE evidence SET review=?, reviewer=? WHERE id=?", (state, self.actor["email"], ev_id))
        self.log("evidence.review", ev_id, {"review": r["review"]}, {"review": state})
        return state

    def evidence(self) -> list:
        with self._c() as c:
            return [{k: r[k] for k in r.keys() if k != "path"} for r in c.execute("SELECT * FROM evidence ORDER BY at")]

    def evidence_file(self, ev_id: str) -> tuple[str, bytes]:
        self.need("view")
        with self._c() as c:
            r = c.execute("SELECT name, path FROM evidence WHERE id=?", (ev_id,)).fetchone()
        if not r:
            raise NotFound(ev_id)
        self.log("evidence.view", ev_id)
        return r["name"], Path(r["path"]).read_bytes()

    # ---- branding for reports (FR-3.13.1 client + consultant logos)
    def set_branding(self, consultant_name: str | None, logos: dict) -> dict:
        self.need("edit_scope")
        b = self.meta("branding")
        if consultant_name is not None:
            b["consultant_name"] = str(consultant_name)[:120]
        (self.dir / "branding").mkdir(exist_ok=True)
        for k, data in logos.items():
            if k not in ("client_logo", "consultant_logo") or not data:
                continue
            if len(data) > 1024 * 1024 or not (data.startswith(b"\x89PNG")):
                raise Invalid("logos: PNG up to 1 MB")
            try:                                                  # a damaged file must not break every later report
                import io as _io
                from PIL import Image
                with Image.open(_io.BytesIO(data)) as im:
                    im.verify()
                with Image.open(_io.BytesIO(data)) as im:
                    im.load()
                    if im.width > 4000 or im.height > 4000:
                        raise Invalid("logos: at most 4000 x 4000 pixels")
            except Invalid:
                raise
            except Exception as ex:  # noqa: BLE001
                raise Invalid("logos: not a readable PNG") from ex
            (self.dir / "branding" / f"{k}.png").write_bytes(data)
            b[k] = sha(data)
        self.set_meta("branding", b)
        self.log("branding.change", "branding", after={k: v for k, v in b.items()})
        return b

    def branding(self) -> dict:
        b = dict(self.meta("branding"))
        for k in ("client_logo", "consultant_logo"):
            p = self.dir / "branding" / f"{k}.png"
            b[k] = p.read_bytes() if p.is_file() else None
        return b

    # ---- overrides (BR-03, BR-14)
    def add_override(self, kind: str, key: str, value, rationale: str) -> int:
        self.need("override")
        if kind not in ("answer", "weight", "target", "domain_score", "phase", "module", "branching"):
            raise Invalid("unknown override kind")
        if len(str(rationale).strip()) < 20:
            raise Invalid("rationale must have at least 20 characters")
        value = _check_override(kind, value)
        with self._c() as c:
            c.execute("UPDATE overrides SET active=0 WHERE kind=? AND key=?", (kind, key))
            oid = c.execute("INSERT INTO overrides(kind,key,value,rationale,actor,at) VALUES(?,?,?,?,?,?)",
                            (kind, key, canon(value), rationale, self.actor["email"], now())).lastrowid
        self.log("override.add", f"{kind}:{key}", after={"value": value, "rationale": rationale})
        return oid

    def remove_override(self, oid: int, rationale: str) -> None:
        self.need("override")
        if len(str(rationale).strip()) < 20:
            raise Invalid("rationale must have at least 20 characters")
        with self._c() as c:
            r = c.execute("SELECT * FROM overrides WHERE id=? AND active=1", (oid,)).fetchone()
            if not r:
                raise NotFound(f"override {oid}")
            c.execute("UPDATE overrides SET active=0 WHERE id=?", (oid,))
        self.log("override.remove", f"{r['kind']}:{r['key']}", {"value": json.loads(r["value"])}, {"rationale": rationale})

    def overrides(self, active_only: bool = True) -> list:
        with self._c() as c:
            rows = c.execute("SELECT * FROM overrides" + (" WHERE active=1" if active_only else "") + " ORDER BY id").fetchall()
        return [{"id": r["id"], "kind": r["kind"], "key": r["key"], "value": json.loads(r["value"]), "rationale": r["rationale"],
                 "by": r["actor"], "at": iso(r["at"]), "active": bool(r["active"])} for r in rows]

    # ---- narrative (FR-3.15, BR-06)
    def set_narrative(self, section: str, text: str, ai_drafted: bool = False) -> int:
        self.need("narrative")
        if ai_drafted and self.row.get("ai_opt_out"):
            raise Forbidden("AI assistance is switched off for this engagement")
        with self._c() as c:
            c.execute("INSERT INTO narrative SELECT ?, COALESCE(MAX(seq), 0) + 1, ?, ?, NULL, ?, ? FROM narrative WHERE section=?",
                      (section, text[:20000], int(ai_drafted), self.actor["email"], now(), section))
            seq = c.execute("SELECT MAX(seq) FROM narrative WHERE section=?", (section,)).fetchone()[0]
        self.log("narrative.ai_draft" if ai_drafted else "narrative.edit", section, after={"seq": seq, "ai_drafted": ai_drafted})
        return seq

    def approve_narrative(self, section: str) -> None:
        self.need("narrative_approve")
        with self._c() as c:
            c.execute("UPDATE narrative SET approved_by=? WHERE section=? AND seq=(SELECT MAX(seq) FROM narrative WHERE section=?)",
                      (self.actor["email"], section, section))
        self.log("narrative.approve", section)

    def narrative(self, for_report: bool = False) -> dict:
        with self._c() as c:
            rows = c.execute("SELECT n.* FROM narrative n JOIN (SELECT section, MAX(seq) s FROM narrative GROUP BY section) m "
                             "ON m.section=n.section AND m.s=n.seq").fetchall()
        out = {}
        for r in rows:
            if for_report and r["ai_drafted"] and not r["approved_by"]:
                continue                                      # AI drafts never reach a report unapproved
            out[r["section"]] = {"text": r["text"], "ai_drafted": bool(r["ai_drafted"]), "approved_by": r["approved_by"]}
        return out

    # ---- versions (FR-3.14.1, immutable)
    def save_version(self, result: dict) -> int:
        self.need("compute")
        with self._c() as c:
            last = c.execute("SELECT n, fingerprint FROM versions ORDER BY n DESC LIMIT 1").fetchone()
            if last and last["fingerprint"] == result["fingerprint"]:
                return last["n"]                              # idempotent: same inputs, same version
            n = (last["n"] if last else 0) + 1
            c.execute("INSERT INTO versions VALUES(?,?,?,?,?,?)", (n, now(), self.actor["email"], canon(self.meta("scope")),
                                                                  result["fingerprint"], canon(result)))
        self.log("version.create", f"v{n}", after={"fingerprint": result["fingerprint"]})
        return n

    def versions(self) -> list:
        with self._c() as c:
            return [{"n": r["n"], "created": iso(r["created"]), "by": r["actor"], "scope": json.loads(r["scope"]),
                     "fingerprint": r["fingerprint"]} for r in c.execute("SELECT n, created, actor, scope, fingerprint FROM versions ORDER BY n")]

    def version(self, n: int | None = None) -> dict | None:
        with self._c() as c:
            r = (c.execute("SELECT * FROM versions WHERE n=?", (n,)) if n else
                 c.execute("SELECT * FROM versions ORDER BY n DESC LIMIT 1")).fetchone()
        return {"n": r["n"], "created": iso(r["created"]), "by": r["actor"], "result": json.loads(r["result"])} if r else None


# ------------------------------------------------------------------ override values (verifier defect 2: bad values broke compute)
def _num(v, lo, hi, what):
    try:
        f = float(v)
    except (TypeError, ValueError) as ex:
        raise Invalid(f"{what} must be a number {lo}-{hi}") from ex
    if not lo <= f <= hi or f != f:
        raise Invalid(f"{what} must be a number {lo}-{hi}")
    return f


def _check_override(kind: str, value):
    if kind in ("answer", "domain_score", "target"):
        return _num(value, 0, 5, kind)
    if kind == "weight":
        f = _num(value, 0, 5, "weight")
        if f <= 0:
            raise Invalid("weight must be above 0")
        return f
    if kind == "phase":
        return int(_num(value, 1, 4, "phase"))
    if kind == "branching":
        if value not in ("include", "exclude"):
            raise Invalid("branching override is include or exclude")
        return value
    if kind == "module":
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            raise Invalid("module override is a list of module ids")
        from . import rules as _R
        known = {m["id"] for m in _R.load("modules")["modules"]}
        bad = [x for x in value if x not in known]
        if bad:
            raise Invalid(f"unknown modules: {bad}")
        return value
    return value


# ------------------------------------------------------------------ evidence helpers
MAGIC = {".pdf": [b"%PDF"], ".png": [b"\x89PNG"], ".jpg": [b"\xff\xd8\xff"], ".jpeg": [b"\xff\xd8\xff"],
         ".docx": [b"PK\x03\x04"], ".xlsx": [b"PK\x03\x04"]}


def _magic_ok(ext: str, data: bytes) -> bool:
    return any(data.startswith(m) for m in MAGIC[ext])


def clamd_scan(addr: str | None, data: bytes, timeout: float = 30) -> tuple[str, str]:
    """clamd INSTREAM. Returns ('clean'|'infected'|'not_scanned'|'error', detail). No scanner -> not_scanned."""
    if not addr:
        return "not_scanned", "no scanner configured (DS_CLAMD)"
    try:
        if addr.startswith("unix:"):
            s = socket.socket(socket.AF_UNIX); s.settimeout(timeout); s.connect(addr[5:])
        else:
            host, port = addr.rsplit(":", 1)
            s = socket.create_connection((host, int(port)), timeout=timeout)
        with s:
            s.sendall(b"zINSTREAM\0")
            for i in range(0, len(data), 65536):
                chunk = data[i:i + 65536]
                s.sendall(struct.pack("!L", len(chunk)) + chunk)
            s.sendall(struct.pack("!L", 0))
            reply = s.recv(4096).decode(errors="replace").strip("\0").strip()
    except OSError as e:
        return "error", f"scanner unreachable: {type(e).__name__}"
    if reply.endswith("OK"):
        return "clean", reply
    if "FOUND" in reply:
        return "infected", reply
    return "error", reply
