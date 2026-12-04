"""Vendored from the SmartTasks bridge 1.6.0 app/sales/routing.py (validation only; storage is crm/local.py).
Rep routing: which CRM users can be booked, for which assessments (topics) and languages, when, from which calendars.

The document is edited in the DeploySmart admin and stored here (PUT /api/v1/calendar/routing, versioned). Shape:
{
  "defaults": {"duration_min": 30, "step_min": 30, "buffer_min": 10, "notice_hours": 24, "horizon_days": 21,
               "max_per_day": 4},
  "reps": [{"id": "anna", "crm_user_id": "<SuiteCRM user id>", "display_name": "Anna", "email": "anna@corp.example",
            "timezone": "Europe/Berlin", "hours": {"mon": [["09:00", "12:00"], ["13:00", "17:00"]], ...},
            "holidays": ["2027-12-24"], "topics": ["security", "governance"] or ["*"], "languages": ["de", "en"] or ["*"],
            "sources": ["suitecrm", "m365"], "active": true, "priority": 10, "max_per_day": 3}]
}
"""
from __future__ import annotations

import re
from typing import Dict, List, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .calendars import SOURCES
from .slots import DAYS, RepHours

KEY = "routing"
DEFAULTS = {"duration_min": 30, "step_min": 30, "buffer_min": 10, "notice_hours": 24, "horizon_days": 21, "max_per_day": 4}
LIMITS = {"duration_min": (15, 240), "step_min": (5, 240), "buffer_min": (0, 120), "notice_hours": (0, 24 * 14),
          "horizon_days": (1, 120), "max_per_day": (0, 50)}
_ID = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_TOK = re.compile(r"^(\*|[a-z0-9_-]{1,40})$")
_HM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$|^24:00$")
_EMAIL = re.compile(r"^[^@\s<>]{1,64}@[^@\s<>]{1,190}\.[A-Za-z]{2,}$")
_CRMID = re.compile(r"^[A-Za-z0-9_.@-]{1,64}$")      # SuiteCRM uuid, HubSpot/Pipedrive number, Salesforce 18-char id, ...
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class RoutingError(ValueError):
    pass


def validate(doc: dict) -> dict:
    """Strict check; returns the normalised document. Anything unknown is an error (no silent drops)."""
    if not isinstance(doc, dict):
        raise RoutingError("routing must be an object")
    unknown = set(doc) - {"defaults", "reps"}
    if unknown:
        raise RoutingError(f"unknown keys {sorted(unknown)}")
    d = dict(DEFAULTS)
    for k, v in (doc.get("defaults") or {}).items():
        if k not in LIMITS:
            raise RoutingError(f"defaults.{k} unknown")
        if not isinstance(v, int) or isinstance(v, bool) or not LIMITS[k][0] <= v <= LIMITS[k][1]:
            raise RoutingError(f"defaults.{k} must be an integer in {LIMITS[k]}")
        d[k] = v
    reps = doc.get("reps") or []
    if not isinstance(reps, list) or len(reps) > 50:
        raise RoutingError("reps must be a list of at most 50")
    out, seen = [], set()
    for i, r in enumerate(reps):
        where = f"reps[{i}]"
        if not isinstance(r, dict):
            raise RoutingError(f"{where} must be an object")
        bad = set(r) - {"id", "crm_user_id", "display_name", "email", "timezone", "hours", "holidays", "topics", "languages",
                        "sources", "active", "priority", "max_per_day"}
        if bad:
            raise RoutingError(f"{where}: unknown keys {sorted(bad)}")
        rid = str(r.get("id", ""))
        if not _ID.match(rid) or rid in seen:
            raise RoutingError(f"{where}.id must be unique, 1-64 of letters, digits, . _ -")
        seen.add(rid)
        if not _CRMID.match(str(r.get("crm_user_id", ""))):
            raise RoutingError(f"{where}.crm_user_id must be the CRM user / owner id")
        name = str(r.get("display_name", "")).strip()
        if not 1 <= len(name) <= 60 or any(c in name for c in "<>{}\"`"):
            raise RoutingError(f"{where}.display_name: 1-60 characters, no markup")
        email = str(r.get("email") or "")
        sources = r.get("sources") or [SOURCES[0]]
        if not isinstance(sources, list) or not sources or any(s not in SOURCES for s in sources) or len(set(sources)) != len(sources):
            raise RoutingError(f"{where}.sources must be a non-empty subset of {list(SOURCES)}")
        if email and not _EMAIL.match(email):
            raise RoutingError(f"{where}.email is not an e-mail address")
        if any(s in ("google", "m365") for s in sources) and not email:
            raise RoutingError(f"{where}.email is required for google / m365 calendars")
        try:
            ZoneInfo(str(r.get("timezone", "")))
        except (ZoneInfoNotFoundError, ValueError):
            raise RoutingError(f"{where}.timezone must be an IANA zone such as Europe/Berlin")
        hours = r.get("hours") or {}
        if not isinstance(hours, dict) or set(hours) - set(DAYS):
            raise RoutingError(f"{where}.hours keys must be {list(DAYS)}")
        for day, spans in hours.items():
            if not isinstance(spans, list) or len(spans) > 6:
                raise RoutingError(f"{where}.hours.{day} must be a list of at most 6 [start, end] pairs")
            last = "00:00"
            for sp in spans:
                if (not isinstance(sp, list) or len(sp) != 2 or not all(isinstance(x, str) and _HM.match(x) for x in sp)
                        or not sp[0] < sp[1] or sp[0] < last):
                    raise RoutingError(f"{where}.hours.{day}: ordered, non-overlapping HH:MM pairs")
                last = sp[1]
        hol = r.get("holidays") or []
        if not isinstance(hol, list) or len(hol) > 400 or any(not (isinstance(h, str) and _DATE.match(h)) for h in hol):
            raise RoutingError(f"{where}.holidays: list of YYYY-MM-DD")
        for k in ("topics", "languages"):
            v = r.get(k) or ["*"]
            if not isinstance(v, list) or not v or len(v) > 20 or any(not (isinstance(x, str) and _TOK.match(x)) for x in v):
                raise RoutingError(f"{where}.{k}: list of short ids or ['*']")
        pr, mx = r.get("priority", 100), r.get("max_per_day", d["max_per_day"])
        for k, v, lim in (("priority", pr, (0, 1000)), ("max_per_day", mx, LIMITS["max_per_day"])):
            if not isinstance(v, int) or isinstance(v, bool) or not lim[0] <= v <= lim[1]:
                raise RoutingError(f"{where}.{k} must be an integer in {lim}")
        out.append({"id": rid, "crm_user_id": r["crm_user_id"], "display_name": name, "email": email,
                    "timezone": r["timezone"], "hours": hours, "holidays": hol, "topics": r.get("topics") or ["*"],
                    "languages": r.get("languages") or ["*"], "sources": sources, "active": bool(r.get("active", True)),
                    "priority": pr, "max_per_day": mx})
    return {"defaults": d, "reps": out}


def eligible(doc: dict, topic: str, lang: str) -> List[dict]:
    def ok(lst, v):
        return "*" in lst or v in lst
    return [r for r in doc.get("reps", []) if r.get("active") and ok(r["topics"], topic) and ok(r["languages"], lang)]


def rep_hours(r: dict) -> RepHours:
    return RepHours(r["id"], r["timezone"], r["hours"], r.get("holidays") or [], r.get("max_per_day", 0), r.get("priority", 100))


def by_id(doc: dict) -> Dict[str, dict]:
    return {r["id"]: r for r in doc.get("reps", [])}
