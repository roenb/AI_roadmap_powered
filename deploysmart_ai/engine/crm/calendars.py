"""Vendored from the SmartTasks bridge 1.6.0 app/sales/calendars.py for DS_BOOKING=routing (no bridge): Google Calendar
(freeBusy) and Microsoft 365 (Graph getSchedule); DeploySmart's own bookings are added by crm/local.py. UTC throughout.

Fail closed: any source error raises CalendarError; the caller then leaves that rep out of the offer (a rep whose
calendar cannot be read is never shown as free). Results are cached CAL_CACHE_S seconds for slot listing; booking
always reads live (cache=False).

Credentials stay in the bridge: a Google service-account key file, an Entra app secret. Nothing calendar-related is
ever sent to DeploySmart except free slot start times.
"""
from __future__ import annotations

import base64
import json
import threading
import time
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import quote

import logging

from .slots import UTC, Interval, crm_dt, iso, parse_utc

logger = logging.getLogger("deploysmart.crm")


class _Settings:
    """DeploySmart names (DS_CAL_*) for the bridge's calendar settings."""
    def __getattr__(self, k):
        import os
        v = os.environ.get("DS_" + k, "")
        if k in ("CAL_GOOGLE_DELEGATED", "CAL_TENTATIVE_BUSY"):
            return v.strip().lower() not in ("0", "false", "no", "off")
        if k == "CAL_WRITE_EVENTS":
            return v.strip().lower() in ("1", "true", "yes", "on")
        if k == "CAL_CACHE_S":
            return float(v or 60)
        return v


settings = _Settings()

GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_FREEBUSY = "https://www.googleapis.com/calendar/v3/freeBusy"
GOOGLE_EVENTS = "https://www.googleapis.com/calendar/v3/calendars/{cal}/events"
GRAPH = "https://graph.microsoft.com/v1.0"
SOURCES = ("deploysmart", "google", "m365")


class CalendarError(Exception):
    pass


def _http(method: str, url: str, *, headers=None, json_body=None, data=None, timeout=15) -> Tuple[int, Any]:
    """The one HTTP call of this module (tests replace it)."""
    import requests
    r = requests.request(method, url, headers=headers or {}, json=json_body, data=data, timeout=timeout)
    try:
        body = r.json() if r.content else {}
    except ValueError:
        body = {"_raw": r.text[:300]}
    return r.status_code, body


http: Callable[..., Tuple[int, Any]] = _http
_cache: Dict[tuple, tuple] = {}
_tokens: Dict[str, tuple] = {}
_lock = threading.Lock()


def _cached(key: tuple, fn: Callable[[], List[Interval]], use_cache: bool) -> List[Interval]:
    now = time.time()
    if use_cache:
        hit = _cache.get(key)
        if hit and hit[0] > now:
            return hit[1]
    v = fn()
    _cache[key] = (now + float(getattr(settings, "CAL_CACHE_S", 60) or 0), v)
    if len(_cache) > 5000:
        for k in [k for k, (exp, _) in _cache.items() if exp < now]:
            _cache.pop(k, None)
    return v


def clear_cache() -> None:
    _cache.clear()
    _tokens.clear()


# ───────────────────────── Google ─────────────────────────
def _google_sa() -> dict:
    path = getattr(settings, "CAL_GOOGLE_SA_FILE", "")
    if not path:
        raise CalendarError("google: CAL_GOOGLE_SA_FILE not set")
    try:
        with open(path, encoding="utf-8") as fh:
            sa = json.load(fh)
        assert sa.get("client_email") and sa.get("private_key")
        return sa
    except Exception as e:  # noqa: BLE001
        raise CalendarError(f"google: cannot read service account key ({type(e).__name__})")


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def google_token(subject: Optional[str], write: bool = False) -> str:
    """Service-account JWT bearer grant (RFC 7523), RS256; `sub` = the rep when domain-wide delegation is used."""
    scope = "https://www.googleapis.com/auth/calendar.events" if write else "https://www.googleapis.com/auth/calendar.freebusy"
    key = f"g|{subject}|{scope}"
    hit = _tokens.get(key)
    if hit and hit[0] > time.time():
        return hit[1]
    sa = _google_sa()
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    now = int(time.time())
    claims = {"iss": sa["client_email"], "scope": scope, "aud": GOOGLE_TOKEN_URL, "iat": now, "exp": now + 3600}
    if subject and getattr(settings, "CAL_GOOGLE_DELEGATED", True):
        claims["sub"] = subject
    signing_input = _b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()) + "." + _b64(json.dumps(claims).encode())
    pk = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    sig = pk.sign(signing_input.encode(), padding.PKCS1v15(), hashes.SHA256())
    st, body = http("POST", GOOGLE_TOKEN_URL, data={"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                                    "assertion": signing_input + "." + _b64(sig)})
    if st != 200 or not body.get("access_token"):
        raise CalendarError(f"google: token {st} {str(body.get('error') or body)[:120]}")
    _tokens[key] = (time.time() + int(body.get("expires_in", 3600)) - 60, body["access_token"])
    return body["access_token"]


def google_busy(rep: dict, start: datetime, end: datetime) -> List[Interval]:
    email = rep.get("email")
    if not email:
        raise CalendarError("google: rep has no calendar email")
    tok = google_token(email)
    st, body = http("POST", GOOGLE_FREEBUSY, headers={"Authorization": f"Bearer {tok}"},
                    json_body={"timeMin": iso(start), "timeMax": iso(end), "items": [{"id": email}]})
    if st != 200:
        raise CalendarError(f"google: freeBusy {st}")
    cal = (body.get("calendars") or {}).get(email) or {}
    if cal.get("errors"):
        # e.g. notFound / internalError: an unreadable calendar is not a free calendar
        raise CalendarError(f"google: calendar error {cal['errors'][0].get('reason', '?')}")
    return [(parse_utc(b["start"]), parse_utc(b["end"])) for b in cal.get("busy") or []]


def google_create(rep: dict, start: datetime, end: datetime, title: str, description: str) -> Optional[str]:
    tok = google_token(rep["email"], write=True)
    st, body = http("POST", GOOGLE_EVENTS.format(cal=quote(rep["email"], safe="")), headers={"Authorization": f"Bearer {tok}"},
                    json_body={"summary": title, "description": description, "start": {"dateTime": iso(start)},
                               "end": {"dateTime": iso(end)}, "transparency": "opaque"})
    if st not in (200, 201):
        raise CalendarError(f"google: create event {st}")
    return body.get("id")


def google_delete(rep: dict, event_id: str) -> None:
    tok = google_token(rep["email"], write=True)
    st, _ = http("DELETE", GOOGLE_EVENTS.format(cal=quote(rep["email"], safe="")) + "/" + quote(event_id, safe=""),
                 headers={"Authorization": f"Bearer {tok}"})
    if st not in (200, 204, 404, 410):
        raise CalendarError(f"google: delete event {st}")


# ───────────────────────── Microsoft 365 ─────────────────────────
def m365_token() -> str:
    t, cid, sec = (getattr(settings, k, "") for k in ("CAL_M365_TENANT", "CAL_M365_CLIENT_ID", "CAL_M365_CLIENT_SECRET"))
    if not (t and cid and sec):
        raise CalendarError("m365: CAL_M365_TENANT / CLIENT_ID / CLIENT_SECRET not set")
    hit = _tokens.get("m365")
    if hit and hit[0] > time.time():
        return hit[1]
    st, body = http("POST", f"https://login.microsoftonline.com/{quote(t, safe='')}/oauth2/v2.0/token",
                    data={"grant_type": "client_credentials", "client_id": cid, "client_secret": sec,
                          "scope": "https://graph.microsoft.com/.default"})
    if st != 200 or not body.get("access_token"):
        raise CalendarError(f"m365: token {st} {str(body.get('error') or '')[:80]}")
    _tokens["m365"] = (time.time() + int(body.get("expires_in", 3600)) - 60, body["access_token"])
    return body["access_token"]


def m365_busy(rep: dict, start: datetime, end: datetime) -> List[Interval]:
    email = rep.get("email")
    if not email:
        raise CalendarError("m365: rep has no calendar email")
    tok = m365_token()
    st, body = http("POST", f"{GRAPH}/users/{quote(email, safe='')}/calendar/getSchedule",
                    headers={"Authorization": f"Bearer {tok}", "Prefer": 'outlook.timezone="UTC"'},
                    json_body={"schedules": [email], "availabilityViewInterval": 15,
                               "startTime": {"dateTime": iso(start)[:-1], "timeZone": "UTC"},
                               "endTime": {"dateTime": iso(end)[:-1], "timeZone": "UTC"}})
    if st != 200:
        raise CalendarError(f"m365: getSchedule {st}")
    sched = next((x for x in body.get("value") or [] if str(x.get("scheduleId", "")).lower() == email.lower()), None)
    if not sched or sched.get("error"):
        raise CalendarError(f"m365: schedule unavailable ({(sched or {}).get('error', {}).get('responseCode', 'missing')})")
    busy_states = {"busy", "oof"}                      # "workingElsewhere" and "free" do not block a call
    if getattr(settings, "CAL_TENTATIVE_BUSY", True):
        busy_states.add("tentative")
    out = []
    for it in sched.get("scheduleItems") or []:
        if it.get("status") in busy_states:
            out.append((parse_utc(it["start"]["dateTime"]), parse_utc(it["end"]["dateTime"])))
    return out


def m365_create(rep: dict, start: datetime, end: datetime, title: str, description: str) -> Optional[str]:
    tok = m365_token()
    st, body = http("POST", f"{GRAPH}/users/{quote(rep['email'], safe='')}/events", headers={"Authorization": f"Bearer {tok}"},
                    json_body={"subject": title, "body": {"contentType": "text", "content": description},
                               "start": {"dateTime": iso(start)[:-1], "timeZone": "UTC"},
                               "end": {"dateTime": iso(end)[:-1], "timeZone": "UTC"}, "showAs": "busy"})
    if st not in (200, 201):
        raise CalendarError(f"m365: create event {st}")
    return body.get("id")


def m365_delete(rep: dict, event_id: str) -> None:
    tok = m365_token()
    st, _ = http("DELETE", f"{GRAPH}/users/{quote(rep['email'], safe='')}/events/{quote(event_id, safe='')}",
                 headers={"Authorization": f"Bearer {tok}"})
    if st not in (200, 204, 404):
        raise CalendarError(f"m365: delete event {st}")


# ───────────────────────── combined ─────────────────────────
BUSY = {"google": google_busy, "m365": m365_busy, "deploysmart": lambda rep, start, end: []}
CREATE = {"google": google_create, "m365": m365_create}
DELETE = {"google": google_delete, "m365": m365_delete}


def busy_for(rep: dict, start: datetime, end: datetime, use_cache: bool = True) -> List[Interval]:
    """Union of every source configured for the rep. Raises CalendarError if any source fails (fail closed)."""
    out: List[Interval] = []
    for src in rep.get("sources") or ["deploysmart"]:
        fn = BUSY.get(src)
        if not fn:
            raise CalendarError(f"unknown calendar source {src!r}")
        key = (src, rep.get("id"), rep.get("crm_user_id"), rep.get("email"), start.isoformat(), end.isoformat())
        out.extend(_cached(key, lambda fn=fn: fn(rep, start, end), use_cache))
    return sorted(out)


def write_targets(rep: dict) -> List[str]:
    """External calendars the booking is also written to (only with CAL_WRITE_EVENTS=1)."""
    if not getattr(settings, "CAL_WRITE_EVENTS", False):
        return []
    return [s for s in rep.get("sources") or [] if s in CREATE]


__all__ = ["CalendarError", "busy_for", "write_targets", "CREATE", "DELETE", "SOURCES", "clear_cache", "crm_dt"]
