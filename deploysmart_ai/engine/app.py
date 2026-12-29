"""HTTP API + static UI.  Run:  python -m engine  (or uvicorn engine.app:app --port 8090)"""
from __future__ import annotations

import asyncio
import hmac
import json
import re
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, i18n, inference, mailer, pipeline, scoring, suite
from .suite import iaiso5
from . import funnel  # noqa: E402
from .rma import l10n as rma_l10n
from .rma import selfservice as rma_ss
from .suite import l10n as suite_i18n
from .config import ENGINE_DIR, get_settings
from .store import Store

s = get_settings()
from .config import THEMES, apply_ui_settings, default_partner, enabled_themes, save_ui_settings  # noqa: E402
apply_ui_settings(s)
store = Store(s.data_dir / "readiness.db")
from .rma import rules as rma_rules  # noqa: E402
rma_rules.set_override_dir(s.data_dir / "rma_config")       # admin edits of the RMA stores (versioned, with history)
from .crm import CRM, CRMError  # noqa: E402
crm = CRM(s, store)
pipeline.HOOKS[:] = [crm.report_ready] if crm.enabled else []
app = FastAPI(title="DeploySmart AI Readiness Engine", version=__version__, docs_url="/api/docs", redoc_url=None)
from . import integration  # noqa: E402
app.include_router(integration.make_router(store, s, crm))
app.include_router(funnel.make_router())
from .rma import routes as rma_routes, store as rma_store  # noqa: E402


def _rma_notify(to: str, subject: str, body: str, ref: str) -> dict:
    """Invitations and review notices through the existing mailer (SmartGate + outbox; SMTP when configured)."""
    from email.message import EmailMessage
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = s.mail_from, to, subject
    m.set_content(body)
    red = EmailMessage()                                       # R10 lock outbox-redaction: no live token on disk
    red["From"], red["To"], red["Subject"] = s.mail_from, to, subject
    import re as _re
    red.set_content(_re.sub(r"(#link=)[\w-]+", r"\1[redacted]", body))
    try:
        return mailer.deliver(s, m, ref, outbox_msg=red)
    except Exception as e:  # noqa: BLE001 - a mail failure never blocks the console; the link is shown there
        return {"sent": False, "smtp": f"error: {type(e).__name__}"}


rma_pf = rma_store.Platform(s.data_dir, s.residency_roots, s.region, s.clamd, notify=_rma_notify)


def _rma_assist(brief: dict, allow_cloud: bool = False) -> dict:
    """AI assistant for the consultant platform: the same council route as the readiness reports (sprintcouncil under
    IAIso governance); with an offline route it returns no text and the API answers 503."""
    plan = inference.plan_route(s, "cloud_ok" if allow_cloud else "local_only")     # R10 lock: local unless the lead allowed cloud
    if plan["route"] == "offline":
        return {"text": "", "route": "offline", "error": "AI assistant unavailable: " + plan.get("reason", "model route offline")}
    out = inference.run_readiness_council(s, plan, brief)
    text = "\n\n".join(f"{x.get('title', '')}: {x.get('summary', '')}".strip(": ") for x in out.sections)
    return {"text": text, "route": out.route, "model": out.model, "run_id": out.run_id, "error": out.error}


app.include_router(rma_routes.make_router(rma_pf, lambda: s.admin_token, lambda: s.public_url, _rma_assist))
from .petition import routes as petition_routes, store as petition_store  # noqa: E402
petitions = petition_store.Store(s.data_dir)
app.include_router(petition_routes.make_router(petitions, s, ENGINE_DIR / "static", lambda m, ref, red: mailer.deliver(s, m, ref, outbox_msg=red)))


@app.on_event("startup")
def _start_crm() -> None:
    crm.start()
STATIC = ENGINE_DIR / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}\.[A-Za-z]{2,}$")


RATE = {"per_min": 120}
_buckets: dict = {}


def _allow(client: str, now: float) -> bool:
    """Token bucket per client for the suite POST endpoints (plan/match/rank): 120 requests a minute, burst 120."""
    cap = RATE["per_min"]
    tokens, last = _buckets.get(client, (cap, now))
    tokens = min(cap, tokens + (now - last) * cap / 60.0)
    if tokens < 1:
        _buckets[client] = (tokens, now)
        return False
    _buckets[client] = (tokens - 1, now)
    if len(_buckets) > 10000:                        # bound memory
        for k in list(_buckets)[:5000]:
            _buckets.pop(k, None)
    return True


@app.middleware("http")
async def suite_rate_limit(request: Request, call_next):
    if request.method == "POST" and request.url.path.startswith("/api/suite/"):
        import time
        if not _allow(request.client.host if request.client else "?", time.monotonic()):
            return JSONResponse({"error": "too many requests - please slow down"}, status_code=429,
                                headers={"Retry-After": "5"})
    return await call_next(request)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "same-origin")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    # Same-origin only: the on-device model, its runtime and weights can never be pulled from elsewhere.
    resp.headers.setdefault("Content-Security-Policy",
                            "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; "
                            "connect-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
    return resp


def _own(aid: str, t: str) -> dict:
    a = store.get(aid)
    if not a or not t or not hmac.compare_digest(a["token"], t):
        raise HTTPException(404, "not found")
    return a


def _admin(token: str | None) -> None:
    if not token or not hmac.compare_digest(token, s.admin_token):
        raise HTTPException(401, "admin token required")


def _public_view(a: dict) -> dict:
    lang = i18n.norm((a.get("profile") or {}).get("lang"))
    keep = ("id", "status", "stage", "company", "name", "created", "result", "call_start", "error")
    out = {k: a.get(k) for k in keep}
    out["lang"] = lang
    out["assessment"] = (a.get("profile") or {}).get("assessment", "readiness")
    if out.get("result"):
        out["result"] = (suite_i18n.result(lang, out["result"]) if out["result"].get("assessment")
                         else i18n.result(lang, out["result"]))
        out["result"]["iaiso5"] = iaiso5.localise(lang, out["result"].get("iaiso5"))
        out["result"]["journey_plan"] = rma_l10n.localise(lang, out["result"].get("journey_plan"),
                                                          rma_l10n.titles_from(out["result"]))
    c = a.get("council") or {}
    out["council"] = {k: c.get(k) for k in ("ran", "route", "model", "sections", "open_questions", "decisions")} if c else None
    out["route"] = {k: (a.get("route") or {}).get(k) for k in ("route", "reason")}
    out["email"] = {k: (a.get("email_status") or {}).get(k) for k in ("sent", "smtp", "to", "held")}
    out["files"] = [{k: f.get(k) for k in ("name", "type", "parsed", "rows", "pages", "words", "redactions")}
                    for f in (a.get("files") or [])]
    if a.get("call_start"):
        out["call"] = {"display": mailer.describe_slot(s, a["call_start"], (a.get("profile") or {}).get("timezone", ""), lang),
                       "minutes": s.call_minutes, "url": s.meeting_url}
    out["has_pdf"] = bool(a.get("pdf"))
    from . import reportgate
    out.update(reportgate.release_state(a, s))
    return out


# ------------------------------------------------------------------------------------------------- pages
@app.get("/", response_class=HTMLResponse)
@app.get("/admin", response_class=HTMLResponse)
def index(request: Request):
    if s.petition_hosts and request.url.path == "/" and (request.url.hostname or "").lower() in s.petition_hosts:
        from fastapi.responses import RedirectResponse
        return RedirectResponse("/petition")                 # a campaign domain that points at this server
    return HTMLResponse((STATIC / "index.html").read_text(encoding="utf-8"),
                        headers={"Cache-Control": "no-store"})


@app.get("/rma", response_class=HTMLResponse)
def rma_console():
    """FS-RMA-001 consultant console and respondent/executive pages (magic link in the URL fragment)."""
    return HTMLResponse((STATIC / "rma.html").read_text(encoding="utf-8"),
                        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
                                 "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; "
                                                            "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})


# ------------------------------------------------------------------------------------------------- public API
@app.get("/api/health")
def health():
    return {"ok": True, "version": __version__}


@app.get("/api/config")
def config(lang: str = Query("en")):
    lang = i18n.norm(lang)
    b = i18n.bundle(lang)
    return {"brand": s.brand, "tagline": s.brand_tagline, "lang": lang, "dir": b["meta"]["dir"],
            "theme": {"id": s.theme if s.theme in enabled_themes() else enabled_themes()[0], "flow": s.flow,
                      "partner": s.partner_brand or default_partner(s.theme), "display_brand": s.display_brand,
                      "scale": s.scale_flow, "ids": list(enabled_themes())},
            "languages": i18n.languages(), "ui": b["ui"], "council_names": b["content"]["council"],
            "council_steps": b["content"].get("council_steps", {}),
            "questionnaire": i18n.questionnaire(lang, scoring.questionnaire()),
            "call": {"minutes": s.call_minutes, "tz": s.call_tz}, "max_files": s.max_files,
            "max_upload_mb": s.max_upload_mb, "rma_saas": rma_ss.replaceable_saas()}


# ------------------------------------------------------------------------------------------------- assessment suite
MAX_JSON = 32 * 1024


async def _json(request: Request) -> dict:
    body = await request.body()
    if len(body) > MAX_JSON:
        raise HTTPException(413, "request too large")
    try:
        data = json.loads(body or b"{}")
    except ValueError as e:
        raise HTTPException(400, "body must be JSON") from e
    if not isinstance(data, dict):
        raise HTTPException(400, "body must be a JSON object")
    return data


def _aid(aid: str) -> str:
    if aid not in suite.ASSESSMENT_IDS:
        raise HTTPException(404, "unknown assessment")
    return aid


@app.get("/api/suite")
def suite_list(lang: str = Query("en")):
    lang = i18n.norm(lang)
    return {"assessments": suite_i18n.listing(lang, suite.listing()), "ui": suite_i18n.ui(lang),
            "report": {k: v for k, v in suite_i18n.report_labels(lang).items() if isinstance(v, str)},
            "glossary": suite_i18n.glossary(lang),
            "options": suite_i18n.options(lang), "ranker": suite_ranker_config(),
            "content_coverage": {x: suite_i18n.content_coverage(x) for x in i18n.SUPPORTED},
            "advice_coverage": {x: suite_i18n.advice_coverage(x) for x in i18n.SUPPORTED}}


@app.get("/api/suite/{aid}")
def suite_definition(aid: str, lang: str = Query("en")):
    return suite_i18n.definition(i18n.norm(lang), suite.public_definition(_aid(aid)))


@app.post("/api/suite/{aid}/plan")
async def suite_plan(aid: str, request: Request, lang: str = Query("en")):
    data = await _json(request)
    pl = suite.plan(_aid(aid), data.get("profile"), data.get("answers"), data.get("followups"))
    return suite_i18n.plan(i18n.norm(lang), pl)


@app.post("/api/suite/match")
async def suite_match(request: Request):
    data = await _json(request)
    return suite.match(str(data.get("text", ""))[:80], suite.normalize_profile(data.get("profile")))


@app.post("/api/suite/rank")
async def suite_rank(request: Request):
    """Optional server-side CPU ranker. Input is structured only (no free text reaches the model); output is a
    permutation of the allowed chip ids or the deterministic prior when the ranker is off or not better."""
    from .suite import ranker
    data = await _json(request)
    p = suite.normalize_profile(data.get("profile"))
    group = str(data.get("group", ""))
    if group not in suite.catalog()["groups"]:
        raise HTTPException(404, "unknown group")
    return ranker.rank(group, p)


def suite_ranker_config() -> dict:
    from .suite import ranker
    return ranker.public_config()


@app.get("/api/slots")
def slots(topic: str = Query("readiness", max_length=40), lang: str = Query("en", max_length=10)):
    """Review-call times. With a rep calendar (bridge or routing) each slot carries an opaque token that names no one."""
    out = crm.slots(re.sub(r"[^a-z0-9_]", "", topic.lower()) or "readiness", i18n.norm(lang))
    if out is None:
        return {"slots": mailer.available_slots(s, store.taken_slots()), "mode": "fixed"}
    return {"slots": [{"start_utc": x["start"], "token": x["token"], "date": x["start"][:10]} for x in out.get("slots", [])],
            "mode": crm.booking, "duration_min": out.get("duration_min")}


@app.post("/api/assessments")
async def create(payload: str = Form(...), files: list[UploadFile] = File(default=[])):
    try:
        data = json.loads(payload)
    except ValueError as e:
        raise HTTPException(400, "payload must be JSON") from e
    profile = {k: str(v)[:500] for k, v in (data.get("profile") or {}).items() if isinstance(v, (str, int, float))}
    if not EMAIL.match(profile.get("email", "")):
        raise HTTPException(422, "a valid email address is required")
    if not profile.get("company", "").strip():
        raise HTTPException(422, "company name is required")
    if not data.get("consent"):
        raise HTTPException(422, "consent is required to process your data")
    profile["data_residency"] = "local_only" if profile.get("data_residency") == "local_only" else "cloud_ok"
    profile["lang"] = i18n.norm(profile.get("lang"))
    if profile.get("industry") and profile["industry"] not in scoring.INDUSTRIES:
        profile["industry"] = "Other"
    kind = data.get("assessment") or "readiness"
    if kind == "readiness":
        answers = {k: int(v) for k, v in (data.get("answers") or {}).items()
                   if k in scoring.Q_BY_ID and str(v).lstrip("-").isdigit()}
    elif kind in suite.ASSESSMENT_IDS:
        sp = data.get("suite_profile") if isinstance(data.get("suite_profile"), dict) else {}
        clean = suite.sanitize(kind, sp | {"industry": profile.get("industry")}, data.get("answers"), data.get("followups"))
        answers = clean["answers"]
        profile["assessment"] = kind
        profile["suite"] = clean["profile"]
        profile["followups"] = clean["followups"]
        profile["dropped"] = clean["dropped"]
        profile["data_residency"] = "local_only" if clean["profile"]["residency"] == "local_only" else profile["data_residency"]
    else:
        raise HTTPException(404, "unknown assessment")
    jsrc = dict(data.get("journey") or {}) if isinstance(data.get("journey"), dict) else {}
    if kind in suite.ASSESSMENT_IDS and isinstance(data.get("suite_profile"), dict):
        jsrc.setdefault("employees", data["suite_profile"].get("employees"))
    profile["journey"] = rma_ss.clean_fields(jsrc)
    _entry = funnel.clean_entry(data.get("entry"))          # risk1: what the visitor chose at the front door
    if _entry:
        profile["entry"] = _entry
    call = data.get("call_start") or None
    call_token = str(data.get("call_token") or "")[:600] or None
    if call and not call_token:
        valid = {x["start_utc"] for x in mailer.available_slots(s, store.taken_slots())}
        if call not in valid:
            raise HTTPException(409, "that call slot is no longer available - please pick another")
    if len(files) > s.max_files:
        raise HTTPException(413, f"at most {s.max_files} files")
    aid, tok = store.create(profile, answers, call)
    if call and call_token:
        try:
            b = crm.book(call_token, profile, aid, kind)
            store.update(aid, booking=b, call_start=b["start"])
        except CRMError as e:
            if e.status in (400, 409, 410):
                store.delete(aid)
                raise HTTPException(409, "that call slot is no longer available - please pick another") from e
            # booking service down: keep the requested time, book it as soon as the service answers
            store.update(aid, booking={"via": crm.booking, "status": "pending", "requested": call})
            crm.outbox.enqueue("bridge" if crm.booking == "bridge" else "local", "book", aid, {"aid": aid, "token": call_token})
            store.event(aid, "crm", "review call requested; the booking is confirmed as soon as the calendar service answers")
    up = s.data_dir / "uploads" / aid
    for i, f in enumerate(files):
        name = Path(f.filename or f"file{i}").name
        ext = Path(name).suffix.lower()
        if ext not in {".csv", ".tsv", ".xlsx", ".json", ".txt", ".md", ".pdf"}:
            store.event(aid, "ingest", i18n.tr(profile["lang"], "ev.skipped_type", name=name))
            continue
        body = await f.read(s.max_upload_mb * 1024 * 1024 + 1)
        if len(body) > s.max_upload_mb * 1024 * 1024:
            store.event(aid, "ingest", i18n.tr(profile["lang"], "ev.skipped_big", name=name, mb=s.max_upload_mb))
            continue
        up.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)[:120]
        (up / f"{i:02d}__{safe}").write_bytes(body)
    store.event(aid, "queued", i18n.tr(profile["lang"], "ev.received"))
    pipeline.submit(s, store, aid)
    return {"id": aid, "token": tok}


@app.get("/api/assessments/{aid}")
def get_one(aid: str, t: str = Query("")):
    return _public_view(_own(aid, t))


@app.get("/api/assessments/{aid}/events")
async def stream(aid: str, request: Request, t: str = Query(""), after: int = Query(0)):
    _own(aid, t)

    async def gen():
        last = after
        idle = 0
        while True:
            if await request.is_disconnected():
                break
            evs = store.events(aid, last)
            for e in evs:
                last = e["id"]
                e["data"].pop("trace", None)
                yield f"id: {e['id']}\nevent: progress\ndata: {json.dumps(e)}\n\n"
            a = store.get(aid)
            if a and a["status"] in ("done", "failed", "review") and not evs:
                yield f"event: end\ndata: {json.dumps({'status': a['status']})}\n\n"
                break
            idle = 0 if evs else idle + 1
            if idle and idle % 30 == 0:
                yield ": keep-alive\n\n"
            await asyncio.sleep(0.5)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@app.get("/api/assessments/{aid}/report.pdf")
def pdf(aid: str, t: str = Query("")):
    a = _own(aid, t)
    from . import reportgate
    path, _lite = reportgate.customer_pdf(a, s)
    if not path or not Path(path).is_file():
        raise HTTPException(404, "report not ready")
    a = {**a, "pdf": str(path)}
    name = re.sub(r"[^A-Za-z0-9]+", "-", a.get("company") or "report").strip("-")[:40]
    kind = (a.get("profile") or {}).get("assessment", "readiness")
    stem = pipeline.FILE_STEMS.get(kind, "AI-Readiness")
    return FileResponse(a["pdf"], media_type="application/pdf", filename=f"{stem}-Report-{name}.pdf")


# ------------------------------------------------------------------------------------------------- admin API
@app.get("/api/assessments/{aid}/report-lite.pdf")
def pdf_lite(aid: str, t: str = Query("")):
    """The summary edition, always available to the customer."""
    a = _own(aid, t)
    from . import reportgate
    path, _ = reportgate.customer_pdf(a, s, lite=True)
    if not path:
        raise HTTPException(404, "summary not ready")
    name = re.sub(r"[^A-Za-z0-9]+", "-", a.get("company") or "report").strip("-")[:40]
    return FileResponse(path, media_type="application/pdf", filename=f"Summary-Report-{name}.pdf")


@app.post("/api/admin/assessments/{aid}/release-full")
def admin_release_full(aid: str, release: bool = Query(True), x_admin_token: str | None = Header(None)):
    """Release (or take back) the full PDF for one assessment. The customer's download button then serves the full report."""
    _admin(x_admin_token)
    a = store.get(aid)
    if not a:
        raise HTTPException(404, "unknown assessment")
    import time as _time
    store.update(aid, full_released=_time.time() if release else 0)
    store.event(aid, "release", "full report released" if release else "full report held again", {})
    return {"id": aid, "full_released": bool(release)}


@app.get("/api/admin/overview")
def admin_overview(x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    rows = []
    for a in store.list():
        res = a.get("result") or {}
        rows.append({"id": a["id"], "token": a["token"], "created": a["created"], "status": a["status"],
                     "stage": a["stage"], "company": a["company"], "email": a["email"], "name": a["name"],
                     "score": res.get("overall"), "level": (res.get("level") or {}).get("name"),
                     "assessment": (a.get("profile") or {}).get("assessment", "readiness"),
                     "route": (a.get("route") or {}).get("route"), "council": bool((a.get("council") or {}).get("ran")),
                     "cost": (a.get("cost") or {}).get("usd"), "email": a.get("email_status"),
                     "lang": (a.get("profile") or {}).get("lang", "en"),
                     "call_start": a.get("call_start"), "error": a.get("error"),
                     "booking": {k: (a.get("booking") or {}).get(k) for k in ("via", "status", "booking_id")} | {
                         "rep": ((a.get("booking") or {}).get("rep") or {}).get("display_name")} if a.get("booking") else None})
    from .suite import l10n as _l
    return {"assessments": rows, "settings": s.public() | {"theme": s.theme, "flow": s.flow, "scale_flow": s.scale_flow},
            "translations": {x: _l.review_status(x) for x in i18n.SUPPORTED}}


@app.get("/api/admin/models")
def admin_models(x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    return {"lan": inference.probe_lan(s), "cloud": inference.cloud_status(s), "route_setting": s.route,
            "plan_cloud_ok": inference.plan_route(s, "cloud_ok"), "plan_local_only": inference.plan_route(s, "local_only"),
            "ranker": {k: v for k, v in suite_ranker_config().items() if k not in ("system", "letters")}}


@app.get("/api/admin/assessments/{aid}")
def admin_one(aid: str, x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    a = store.get(aid)
    if not a:
        raise HTTPException(404)
    a["events"] = store.events(aid)
    return a


@app.post("/api/admin/assessments/{aid}/send")
def admin_send(aid: str, x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    a = store.get(aid)
    if not a or not a.get("pdf"):
        raise HTTPException(409, "no report to send yet")
    return pipeline.send(s, store, aid)


@app.post("/api/admin/assessments/{aid}/rerun")
def admin_rerun(aid: str, x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    if not store.get(aid):
        raise HTTPException(404)
    store.update(aid, status="queued", stage="queued", error=None)
    store.event(aid, "queued", i18n.tr((store.get(aid)["profile"] or {}).get("lang"), "ev.rerun"))
    pipeline.submit(s, store, aid)
    return {"ok": True}


# --------------------------------------------------------------------------------------------- admin: design
@app.get("/api/admin/design")
def admin_design(x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    return {"theme": s.theme, "flow": s.flow_setting, "effective_flow": s.flow, "scale": s.scale_flow,
            "partner": s.partner_brand, "display_brand": s.display_brand, "enabled_themes": list(enabled_themes()), "themes": [
                {"id": "deploysmart", "name": "DeploySmart", "about": "Navy and teal, the original look"},
                {"id": "jv", "name": "DeploySmart × tok ai", "about": "Warm sand and cocoa, teal, bronze; mirrored flow"},
                {"id": "st", "name": "SmartTasks × tok ai", "about": "SmartTasks desktop UI on tok ai's warm canvas; logo coral and blue"},
                {"id": "ta", "name": "TORK × DeploySmart: A Handover", "about": "SmartTasks light workspace; TORK bronze as the action colour and a TORK logo lockup"},
                {"id": "tb", "name": "TORK × DeploySmart: B Door and workspace", "about": "Onyx TORK header and front door that hand over to the light SmartTasks workspace"},
                {"id": "tc", "name": "TORK × DeploySmart: C TORK-led dark", "about": "Onyx and bronze throughout; SmartTasks coral and blue as signal colours"}]}


@app.put("/api/admin/design")
async def admin_design_put(request: Request, x_admin_token: str | None = Header(None)):
    """Switch the CI for everyone, live: web pages on their next load, PDFs and e-mails from the next report on."""
    _admin(x_admin_token)
    body = await _json(request)
    try:
        d = save_ui_settings(s, str(body.get("theme")), str(body.get("flow") or "auto"), str(body.get("scale") or "follow"),
                             str(body.get("partner") or ""))
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    return {"ok": True, **d, "display_brand": s.display_brand}


# --------------------------------------------------------------------------------------------- admin: CRM
def _crm_call(fn, *a):
    try:
        return fn(*a)
    except CRMError as e:
        raise HTTPException(e.status if 400 <= e.status < 500 else 502, str(e)) from e


@app.get("/api/admin/crm")
def admin_crm(x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    stats, jobs = crm.outbox.list(60)
    origins = None
    if crm.bridge:
        try:
            origins = crm.bridge.origins().get("origins")
        except CRMError:
            origins = None
    return {"connectors": crm.names, "booking": crm.booking, "evidence": s.crm_evidence, "health": crm.health() if crm.enabled else [],
            "outbox": {"stats": stats, "jobs": jobs}, "origins": origins}


@app.post("/api/admin/crm/outbox/{jid}/retry")
def admin_crm_retry(jid: int, x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    return {"ok": crm.outbox.retry(jid)}


@app.get("/api/admin/routing")
def admin_routing(x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    out = _crm_call(crm.routing)
    out["topics"] = ["readiness", *suite.ASSESSMENT_IDS]
    out["languages"] = list(i18n.SUPPORTED)
    return out


@app.put("/api/admin/routing")
async def admin_routing_put(request: Request, x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    body = await _json(request)
    return _crm_call(crm.save_routing, body.get("routing") or {}, int(body.get("base_version") or 0))


@app.post("/api/admin/journeys/dry-run")
async def admin_dry_run(request: Request, x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    if not crm.bridge:
        raise HTTPException(409, "journeys run in the SmartTasks bridge (DS_CRM=bridge)")
    body = await _json(request)
    return _crm_call(crm.bridge.dry_run, str(body.get("journey") or "assessment_follow_up"), dict(body.get("ctx") or {}))


@app.post("/api/admin/assessments/{aid}/cancel-call")
def admin_cancel_call(aid: str, x_admin_token: str | None = Header(None)):
    _admin(x_admin_token)
    a = store.get(aid)
    if not a or not (a.get("booking") or {}).get("booking_id"):
        raise HTTPException(409, "no booked call")
    res = _crm_call(crm.cancel, a)
    store.update(aid, booking={**a["booking"], "status": "cancelled"}, call_start=None)
    store.event(aid, "crm", "review call cancelled by the admin")
    return res


@app.post("/api/admin/erase")
async def admin_erase(request: Request, x_admin_token: str | None = Header(None)):
    """GDPR erasure of one person: their assessments, reports and uploads here, and (through the outbox) every CRM."""
    _admin(x_admin_token)
    body = await _json(request)
    email = str(body.get("email") or "").strip()
    if not EMAIL.match(email):
        raise HTTPException(422, "a valid email address is required")
    rows = store.by_email(email)
    ids = [a["id"] for a in rows]
    res = crm.erase(email, ids) if crm.enabled else {}
    import shutil
    for a in rows:
        for p in (s.data_dir / "reports" / f"{a['id']}.pdf", s.data_dir / "uploads" / a["id"]):
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
            elif p.exists():
                p.unlink()
        store.delete(a["id"])
    return {"assessments_deleted": len(ids), "petition_signatures_deleted": petitions.erase(email), **res}


@app.exception_handler(HTTPException)
async def http_err(_req: Request, exc: HTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)
