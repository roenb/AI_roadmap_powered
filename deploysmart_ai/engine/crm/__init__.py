"""CRM integration of DeploySmart.

DS_CRM        comma-separated connectors: bridge (SuiteCRM through the SmartTasks bridge), hubspot, salesforce, pipedrive,
              zoho, dynamics, webhook. Empty = no CRM (the engine works exactly as before).
DS_BOOKING    auto | bridge | routing | fixed
              bridge  : slots and bookings from the bridge (SuiteCRM + Google/M365 rep calendars)
              routing : DeploySmart runs the rep calendars itself (Google/M365 + its own bookings); meetings go to the CRMs
              fixed   : the original fixed schedule (DS_CALL_HOURS)
              auto    : bridge if DS_CRM has bridge, else routing if reps are configured, else fixed
Every CRM write goes through the outbox (crm/outbox.py): a CRM outage never fails a customer's form.
"""
from __future__ import annotations

import hashlib
import logging
import time
from typing import Any, Dict, List, Optional

from . import facts as factsmod
from .bridge import Bridge
from .http import CRMError
from .local import Local
from .outbox import Outbox
from .vendors import VENDORS

log = logging.getLogger("deploysmart.crm")
KNOWN = ("bridge",) + tuple(VENDORS)


class CRM:
    def __init__(self, s, store):
        self.s, self.store = s, store
        self.names = [n for n in (x.strip().lower() for x in (s.crm or "").split(",")) if n]
        bad = [n for n in self.names if n not in KNOWN]
        if bad:
            log.error("DS_CRM: unknown connector(s) %s - ignored (known: %s)", bad, ", ".join(KNOWN))
            self.names = [n for n in self.names if n in KNOWN]
        self.bridge = Bridge(s.bridge_url, s.bridge_client_id, s.bridge_secret_env) if "bridge" in self.names else None
        self.vendors = {n: VENDORS[n](s) for n in self.names if n in VENDORS}
        self.outbox = Outbox(s.data_dir / "crm" / "outbox.db")
        self.local = Local(s.data_dir / "crm", s.admin_token or s.public_url)
        self._slot_cache: Dict[tuple, tuple] = {}

    @property
    def enabled(self) -> bool:
        return bool(self.names)

    @property
    def booking(self) -> str:
        b = self.s.booking
        if b in ("bridge", "routing", "fixed"):
            return b if (b != "bridge" or self.bridge) else "fixed"
        if self.bridge:
            return "bridge"
        return "routing" if self.local.load()[0].get("reps") else "fixed"

    def start(self) -> None:
        if self.enabled:
            self.outbox.start(self.handle, interval=self.s.crm_outbox_interval_s)

    # ───────────────────────── booking ─────────────────────────
    def slots(self, topic: str, lang: str) -> Optional[dict]:
        """None = use the fixed schedule. Cached 30 s per topic/language (the bridge also caches calendars)."""
        mode = self.booking
        if mode == "fixed":
            return None
        k = (mode, topic, lang)
        hit = self._slot_cache.get(k)
        if hit and hit[0] > time.time():
            return hit[1]
        try:
            out = self.bridge.slots(topic, lang) if mode == "bridge" else self.local.slots(topic, lang)
        except CRMError as e:
            log.warning("slots from %s failed: %s", mode, e)
            if self.s.booking_fallback:
                return None
            return {"slots": [], "error": "unavailable"}
        self._slot_cache[k] = (time.time() + 30, out)
        return out

    def book(self, token: str, profile: dict, aid: str, topic_title: str) -> dict:
        """Synchronous (the customer waits for the answer). Raises CRMError: 409/410 -> pick again; other -> fallback."""
        self._slot_cache.clear()
        if self.booking == "bridge":
            name = str(profile.get("name") or "").split()
            person = {"email": profile.get("email"), "first_name": " ".join(name[:-1]), "last_name": name[-1] if name else "",
                      "company": profile.get("company", ""), "role": profile.get("role", ""), "lang": profile.get("lang", "en")}
            b = self.bridge.book(token, person, aid, topic_title, idem=f"book:{aid}")
            return {"via": "bridge", "booking_id": b["booking_id"], "start": b["start"], "end": b["end"], "rep": b.get("rep") or {}}
        b = self.local.book(token, str(profile.get("email") or ""), aid)
        for n in self.vendors:
            self.outbox.enqueue(n, "meeting", aid, {"aid": aid, "booking": b})
        return {"via": "routing", **b}

    def cancel(self, a: dict) -> dict:
        bk = a.get("booking") or {}
        if bk.get("via") == "bridge" and self.bridge:
            return self.bridge.cancel(bk["booking_id"], "cancelled by DeploySmart admin")
        r = self.local.cancel(bk.get("booking_id", ""))
        for n in self.vendors:
            self.outbox.enqueue(n, "cancel_meeting", a["id"], {"aid": a["id"]})
        return {"status": "cancelled" if r else "unchanged"}

    # ───────────────────────── after the report ─────────────────────────
    def report_ready(self, aid: str) -> None:
        for n in self.names:
            self.outbox.enqueue(n, "push", aid, {"aid": aid})

    def handle(self, job: dict) -> dict:
        import json
        payload = json.loads(job["payload"] or "{}")
        a = self.store.get(payload.get("aid") or job["ref"])
        if not a and job["op"] not in ("erase",):
            return {"skipped": "assessment no longer exists"}
        name, op = job["connector"], job["op"]
        if op == "book":                                       # retry of a booking that met an outage at submit time
            a = self.store.get(payload["aid"])
            b = self.book(payload["token"], a["profile"], a["id"], (a.get("profile") or {}).get("assessment", "readiness"))
            self.store.update(a["id"], booking=b, call_start=b["start"])
            self.store.event(a["id"], "crm", f"review call confirmed for {b['start']}")
            return {"booking_id": b["booking_id"]}
        if op == "erase":
            return (self.bridge.erase(payload["email"], payload.get("assessment_ids") or []) if name == "bridge"
                    else self.vendors[name].erase(payload["email"]))
        bk = a.get("booking") or None
        booking = {"booking_id": bk.get("booking_id"), "start_utc": bk.get("start")} if bk else None
        f = factsmod.build(a, self.s.public_url, booking)
        if name == "bridge":
            return self._push_bridge(a, f)
        v = self.vendors[name]
        owner = (bk or {}).get("owner") or None
        if op == "push":
            pdf = factsmod.read_pdf(a)
            zip_ = factsmod.evidence_zip(a, f, pdf, _version()) if self.s.crm_evidence in ("zip", "both") else None
            return v.push(f, pdf if self.s.crm_evidence in ("pdf", "both") else None, zip_, owner)
        if op == "meeting":
            from .slots import parse_utc
            mid = v.meeting(f, parse_utc(payload["booking"]["start"]), parse_utc(payload["booking"]["end"]), payload["booking"].get("owner"))
            return {"meeting": mid}
        if op == "cancel_meeting":
            done = self.outbox.get(name, "meeting", a["id"])
            mid = (json.loads(done["result"] or "{}") if done and done.get("result") else {}).get("meeting")
            if mid:
                v.cancel_meeting(mid)
            return {"cancelled": mid}
        raise CRMError(f"unknown op {op}", 0, False)

    def _push_bridge(self, a: dict, f: dict) -> dict:
        pdf = factsmod.read_pdf(a)
        mode = self.s.crm_evidence
        if pdf and mode in ("pdf", "both"):
            self.bridge.upload(a["id"], pdf, f"DeploySmart-{f['report_ref']}.pdf")
        elif mode == "zip":
            self.bridge.upload(a["id"], factsmod.evidence_zip(a, f, pdf, _version()), f"DeploySmart-{f['report_ref']}-evidence.zip")
        res = self.bridge.assessment(f, idem=f"assessment:{a['id']}:{hashlib.sha256(str(f['result']['overall']).encode()).hexdigest()[:8]}")
        return {"lead": res.get("lead"), "evidence": res.get("evidence"), "journeys": len(res.get("journey_runs") or [])}

    # ───────────────────────── admin ─────────────────────────
    def health(self) -> List[dict]:
        out = []
        if self.bridge:
            try:
                st = self.bridge.status()
                out.append({"name": "bridge", "ok": True, "detail": st})
            except CRMError as e:
                out.append({"name": "bridge", "ok": False, "detail": str(e)})
        for n, v in self.vendors.items():
            try:
                out.append({"name": n, **v.health()})
            except CRMError as e:
                out.append({"name": n, "ok": False, "detail": str(e)})
        return out

    def routing(self) -> dict:
        if self.booking == "bridge" or (self.bridge and self.s.booking != "routing"):
            r = self.bridge.routing()
            try:
                users = self.bridge.crm_users().get("users", [])
            except CRMError:
                users = []
            return {"source": "bridge", "routing": r["routing"], "version": r["version"], "users": users,
                    "sources": ["suitecrm", "google", "m365"]}
        doc, v = self.local.load()
        return {"source": "local", "routing": doc, "version": v, "users": [], "sources": ["deploysmart", "google", "m365"]}

    def save_routing(self, doc: dict, base_version: int) -> dict:
        self._slot_cache.clear()
        if self.bridge and self.s.booking != "routing":
            return self.bridge.put_routing(doc, base_version)
        try:
            norm, v = self.local.save(doc, base_version)
        except routing_error() as e:
            raise CRMError(str(e), 422, False)
        return {"ok": True, "version": v, "reps": len(norm["reps"])}

    def erase(self, email: str, assessment_ids: List[str]) -> dict:
        """Queue erasure in every CRM (the outbox retries), remove local bookings and queued jobs of the person."""
        n = self.local.erase(email)
        for aid in assessment_ids:
            self.outbox.forget(aid)
        ref = "erase:" + hashlib.sha256(email.lower().encode()).hexdigest()[:24]
        for name in self.names:
            self.outbox.enqueue(name, "erase", ref, {"email": email, "assessment_ids": assessment_ids})
        return {"local_bookings": n, "queued": self.names}


def _version() -> str:
    from .. import __version__
    return __version__


def routing_error():
    from .routing import RoutingError
    return RoutingError


__all__ = ["CRM", "CRMError", "KNOWN", "Any"]
