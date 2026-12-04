"""SuiteCRM through the SmartTasks bridge (DS_CRM=bridge). DeploySmart never holds CRM or calendar credentials: it is a
hub client of the bridge (`python -m app.hub.admin create deploysmart`) and signs every request.

Signature (bridge HUB_API.md section 4): hex HMAC-SHA256(secret, f"{ts}.{METHOD}.{path?query}.{idempotency key}.{sha256(body)}")
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import uuid
from typing import Any, Dict, Optional
from urllib.parse import quote, urlencode

from . import http
from .http import CRMError


class Bridge:
    def __init__(self, url: str, client_id: str, secret_env: str = "DS_BRIDGE_CLIENT_SECRET", timeout: float = 20.0):
        self.url, self.client_id, self.secret_env, self.timeout = url.rstrip("/"), client_id, secret_env, timeout

    @property
    def configured(self) -> bool:
        return bool(self.url and self.client_id and os.environ.get(self.secret_env))

    def _headers(self, method: str, path: str, body: bytes, idem: Optional[str], ctype: str) -> Dict[str, str]:
        secret = os.environ.get(self.secret_env, "")
        if not (self.url and self.client_id and secret):
            raise CRMError("bridge not configured (DS_BRIDGE_URL, DS_BRIDGE_CLIENT_ID, DS_BRIDGE_CLIENT_SECRET)", 0, False)
        ts, idem = str(int(time.time() * 1000)), (idem or uuid.uuid4().hex)[:200]
        sig = hmac.new(secret.encode(), f"{ts}.{method}.{path}.{idem}.{hashlib.sha256(body).hexdigest()}".encode(),
                       hashlib.sha256).hexdigest()
        return {"x-client-id": self.client_id, "x-ts": ts, "x-idempotency-key": idem, "x-signature": sig, "Content-Type": ctype}

    def call(self, method: str, path: str, body: Any = None, *, raw: Optional[bytes] = None, params: Optional[dict] = None,
             idem: Optional[str] = None, extra_headers: Optional[dict] = None, timeout: Optional[float] = None) -> Any:
        full = "/api/v1" + path + ("?" + urlencode(params) if params else "")
        data = raw if raw is not None else (json.dumps(body, ensure_ascii=False).encode() if body is not None else b"")
        h = self._headers(method, full, data, idem, "application/octet-stream" if raw is not None else "application/json")
        h.update(extra_headers or {})
        return http.call(method, self.url + full, headers=h, content=data if (body is not None or raw is not None) else None,
                         timeout=timeout or self.timeout)

    # calendar
    def slots(self, topic: str, lang: str) -> dict:
        return self.call("GET", "/calendar/slots", params={"topic": topic, "lang": lang}, timeout=10)

    def book(self, token: str, person: dict, assessment_ref: str, topic_title: str, idem: str) -> dict:
        return self.call("POST", "/calendar/book", {"token": token, "person": person, "assessment_ref": assessment_ref,
                                                    "topic_title": topic_title}, idem=idem, timeout=25)

    def cancel(self, booking_id: str, reason: str = "") -> dict:
        return self.call("POST", f"/calendar/bookings/{quote(booking_id, safe='')}/cancel", {"reason": reason},
                         idem=f"cancel:{booking_id}")

    def routing(self) -> dict:
        return self.call("GET", "/calendar/routing")

    def put_routing(self, routing: dict, base_version: int) -> dict:
        return self.call("PUT", "/calendar/routing", {"routing": routing, "base_version": base_version})

    def crm_users(self) -> dict:
        return self.call("GET", "/calendar/crm-users")

    # leads + evidence
    def upload(self, key: str, raw: bytes, filename: str) -> dict:
        return self.call("POST", f"/evidence/deploysmart/{quote(key, safe=':._-')}", raw=raw, idem=f"ev:{key}:{hashlib.sha256(raw).hexdigest()[:16]}",
                         extra_headers={"x-filename": filename}, timeout=60)

    def assessment(self, payload: dict, idem: str) -> dict:
        return self.call("POST", "/leads/assessment", payload, idem=idem, timeout=60)

    def erase(self, email: str, assessment_ids: list) -> dict:
        return self.call("POST", "/leads/erase", {"email": email, "assessment_ids": assessment_ids}, timeout=120)

    def status(self) -> dict:
        return self.call("GET", "/sales/status", timeout=10)

    def origins(self) -> dict:
        return self.call("GET", "/evidence/origins", timeout=15)

    def dry_run(self, journey: str, ctx: dict) -> dict:
        return self.call("POST", "/journeys/dry-run", {"journey": journey, "ctx": ctx}, timeout=20)
