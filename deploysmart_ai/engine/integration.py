"""Integration pull API for external systems (e.g. SmartEnterprise).

Added surface, mounted by app.py with one line: `app.include_router(integration.make_router(store, s, crm))`.
Lets a trusted integration poll for completed assessments, read the full record, pull the
branded report PDF the engine already generates, acknowledge, and erase (data minimization).

Auth: a dedicated, least-privilege `X-Integration-Token` (DS_INTEGRATION_TOKEN); the full admin
token is also accepted. Scope is read + ack + erase only — never rerun/send/design.
"""
from __future__ import annotations
import hmac, time
from datetime import datetime, timezone
from pathlib import Path
from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import FileResponse
from . import funnel

COMPLETED = ("done", "review")

def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def make_router(store, s, crm=None) -> APIRouter:
    r = APIRouter(prefix="/api/integration", tags=["integration"])

    def _guard(token: str | None) -> None:
        valid = [t for t in (getattr(s, "integration_token", "") or "", getattr(s, "admin_token", "") or "") if t]
        if not token or not any(hmac.compare_digest(token, v) for v in valid):
            raise HTTPException(401, "integration token required")

    def _summary(a: dict) -> dict:
        p = a.get("profile") or {}; res = a.get("result") or {}
        return {"id": a["id"], "created": a["created"], "submitted_at": _iso(a["created"]),
                "status": a["status"], "kind": p.get("assessment", "readiness"),
                "company": a.get("company"), "industry": p.get("industry"),
                "region": p.get("region") or p.get("country"), "lang": p.get("lang"),
                "email": a.get("email"), "delivery_pref": p.get("delivery_pref", "wait"),
                "overall": res.get("overall"), "pulled": a.get("integration_pulled")}

    def _full(a: dict) -> dict:
        p = a.get("profile") or {}; res = a.get("result") or {}
        name = (a.get("name") or p.get("name") or "").strip()
        first, _, last = name.partition(" ")
        return {**_summary(a),
                "person": {"first_name": first, "last_name": last, "email": a.get("email"), "role": p.get("role")},
                "employees": p.get("employees"),
                "readiness": {"overall": res.get("overall"), "level": res.get("level"),
                              "dimensions": res.get("dimensions") or [], "iaiso5": res.get("iaiso5") or {},
                              "journey_plan": res.get("journey_plan") or {}},
                "risk_profile": funnel.risk_profile(a),
                "answers": a.get("answers") or {},
                "assigned_rep": (a.get("booking") or {}).get("rep") if isinstance(a.get("booking"), dict) else None,
                "has_pdf": bool(a.get("pdf") and Path(a["pdf"]).is_file())}

    @r.get("/assessments")
    def list_new(since: float = Query(0.0), status: str = Query("new"),
                 limit: int = Query(50, le=200), x_integration_token: str | None = Header(None)):
        _guard(x_integration_token)
        items = [a for a in store.list(2000) if a["created"] > since and a["status"] in COMPLETED]
        if status == "new":
            items = [a for a in items if not a.get("integration_pulled")]
        items = sorted(items, key=lambda a: a["created"])[:limit]
        return {"items": [_summary(a) for a in items],
                "next_cursor": max([a["created"] for a in items], default=since)}

    @r.get("/assessments/{aid}")
    def detail(aid: str, x_integration_token: str | None = Header(None)):
        _guard(x_integration_token)
        a = store.get(aid)
        if not a: raise HTTPException(404, "unknown assessment")
        return _full(a)

    @r.get("/assessments/{aid}/report.pdf")
    def report(aid: str, x_integration_token: str | None = Header(None)):
        _guard(x_integration_token)
        a = store.get(aid)
        if not a or not a.get("pdf") or not Path(a["pdf"]).is_file():
            raise HTTPException(404, "report not ready")
        return FileResponse(a["pdf"], media_type="application/pdf", filename=f"{aid}.pdf")

    @r.post("/assessments/{aid}/ack")
    def ack(aid: str, x_integration_token: str | None = Header(None)):
        _guard(x_integration_token)
        if not store.get(aid): raise HTTPException(404, "unknown assessment")
        store.update(aid, integration_pulled=time.time())
        return {"acked": aid}

    @r.delete("/assessments/{aid}")
    def erase(aid: str, delete_contact: bool = Query(False), x_integration_token: str | None = Header(None)):
        _guard(x_integration_token)
        a = store.get(aid)
        if not a: raise HTTPException(404, "unknown assessment")
        removed = {"id": aid, "crm": None, "pdf": False, "erased": False}
        if crm is not None and a.get("email"):
            try:
                removed["crm"] = crm.erase(a["email"], [aid])
            except Exception as e:
                removed["crm_error"] = str(e)
        if a.get("pdf") and Path(a["pdf"]).is_file():
            try: Path(a["pdf"]).unlink(); removed["pdf"] = True
            except Exception: pass
        store.delete(aid); removed["erased"] = True
        return removed

    return r
