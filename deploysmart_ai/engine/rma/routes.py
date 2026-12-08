"""HTTP API of the consultant platform (/api/rma). Auth: consultant/admin session (Authorization: Bearer) or a
magic link (X-RMA-Link). Every engagement route goes through Platform.scoped(), the single data-access layer."""
from __future__ import annotations

import hmac
from datetime import date

import time

from fastapi import APIRouter, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import Response

from . import core, exports
from . import rules as R
from .store import Forbidden, Invalid, NotFound, Platform, TooMany

MIME = {"gaps.xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "roadmap.xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "gaps.csv": "text/csv; charset=utf-8", "gaps.json": "application/json", "roadmap.xml": "application/xml",
        "gantt.pdf": "application/pdf", "report.pdf": "application/pdf",
        "report.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}


def section_index() -> dict:
    bank = R.load("questions")
    idx = {q["id"]: "profile" for q in bank["tier0"]}
    idx.update({q["id"]: "profile" for q in bank.get("tier4_profile", [])})
    for sub, qs in bank["tier1"].items():
        idx.update({q["id"]: f"foundation:{sub}" for q in qs})
    for d in bank["domains"]:
        idx.update({q["id"]: f"domain:{d['id']}" for q in d["questions"]})
    for sub, qs in bank["tier3"].items():
        idx.update({q["id"]: f"tier3:{sub}" for q in qs})
    for sub, qs in bank["tier4"].items():
        idx.update({q["id"]: f"ai:{sub}" for q in qs})
    return idx


def make_router(pf: Platform, admin_token_getter, public_url_getter=lambda: "", assist=None) -> APIRouter:
    """assist(brief, allow_cloud) -> {"text", "model", "route", "run_id"} runs the AI assistant through the council route only
    (sprintcouncil / IAIso via inference.run_readiness_council); None or an offline route -> 503, never invented text."""
    from fastapi import Depends
    from .store import CLIENT_IP

    async def _ip(request: Request):                          # async: the value then flows into the threadpool handlers
        CLIENT_IP.set(request.client.host if request.client else "")
    r = APIRouter(prefix="/api/rma", tags=["rma"], dependencies=[Depends(_ip)])
    SEC = section_index()
    from .core import question_index
    NA_OK = {q for q, m in question_index(R.load("questions")).items() if m["q"].get("na_allowed")}
    sec_of = lambda q: SEC.get(q, "unknown")                 # noqa: E731

    def err(fn):
        try:
            return fn()
        except Forbidden as e:
            raise HTTPException(403, str(e)) from e
        except NotFound as e:
            raise HTTPException(404, f"not found: {e}") from e
        except Invalid as e:
            raise HTTPException(422, str(e)) from e
        except TooMany as e:
            raise HTTPException(429, str(e)) from e

    def actor(authorization: str | None, link: str | None) -> dict:
        a = None
        if authorization and authorization.lower().startswith("bearer "):
            a = pf.actor_from_session(authorization[7:].strip())
        if not a and link:
            a = pf.actor_from_link(link)
        if not a:
            raise HTTPException(401, "login or a valid link required")
        return a

    def ip(req: Request) -> str:
        return req.client.host if req.client else ""

    # ---------------------------------------------------------------- users / login
    @r.post("/users")
    def create_user(body: dict, x_admin_token: str | None = Header(None)):
        tok = admin_token_getter()
        if not x_admin_token or not hmac.compare_digest(x_admin_token, tok):
            raise HTTPException(401, "admin token required")
        return err(lambda: pf.create_user(body.get("email", ""), body.get("name", ""), body.get("role", "consultant"),
                                          body.get("password", ""), "admin-token"))

    @r.post("/login")
    def login(body: dict, request: Request):
        return {"token": err(lambda: pf.login(body.get("email", ""), body.get("password", ""), ip(request)))}

    @r.post("/sign_out_everywhere")
    def sign_out_all(authorization: str | None = Header(None)):
        a = actor(authorization, None)
        pf.sign_out_everywhere(a["email"], a["email"])
        return {"ok": True}

    @r.get("/bank")
    def bank(authorization: str | None = Header(None)):
        actor(authorization, None)
        b = R.load("questions")
        return {"tier0": b["tier0"], "anchors": b.get("anchors"), "version": b.get("version")}

    @r.get("/me")
    def me(authorization: str | None = Header(None), x_rma_link: str | None = Header(None)):
        a = actor(authorization, x_rma_link)
        return {k: a.get(k) for k in ("email", "role", "kind", "eid", "link_role")}

    # ---------------------------------------------------------------- engagements
    @r.get("/engagements")
    def list_eng(authorization: str | None = Header(None)):
        a = actor(authorization, None)
        return {"items": pf.list_for(a)}

    @r.post("/engagements")
    def create_eng(body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        tmpl = next((t for t in R.load("templates")["templates"] if t["id"] == body.get("template")), None)
        if body.get("template") and not tmpl:
            raise HTTPException(422, "unknown template")
        scope = dict(body.get("scope") or {})
        if tmpl:
            scope = {"tiers": tmpl.get("tiers", [0, 1, 2, 3, 4]), "domains": tmpl.get("domains"), "template": tmpl["id"], **scope}
        eid = err(lambda: pf.create_engagement(a, client=body.get("client", ""), sector=body.get("sector", ""),
                                               kind=body.get("kind", "new"), start=body.get("start", ""), target=body.get("target", ""),
                                               confidentiality=body.get("confidentiality", "confidential"),
                                               residency=body.get("residency", "EU"), profile=body.get("profile") or {}, scope=scope,
                                               retention_days=body.get("retention_days")))
        return {"id": eid}

    @r.get("/engagements/{eid}")
    def get_eng(eid: str, authorization: str | None = Header(None), x_rma_link: str | None = Header(None)):
        a = actor(authorization, x_rma_link)
        e = err(lambda: pf.scoped(eid, a, "view_report" if a["kind"] == "link" else "view"))
        out = {"engagement": e.row, "roles": sorted(e.roles), "can": {k: e.can(k) for k in
                                                                         ("view", "edit_scope", "assign", "respond", "review", "override",
                                                                          "compute", "export", "narrative", "narrative_approve", "audit", "erase")}}
        if e.can("view"):
            ans, st = e.answers(), e.statuses()
            mem = pf.members(eid)
            prog = []
            for m in mem:
                if m["role"] == "respondent":
                    qs = [q for q, s in SEC.items() if s in m["sections"]]
                    done = sum(1 for q in qs if q in ans and ans[q]["by"] == m["email"])
                    prog.append({"email": m["email"], "sections": m["sections"], "answered": done, "total": len(qs)})
            live = e.meta("live")
            if live and live.get("at", 0) < getattr(pf, "config_changed_at", 0):
                live = refresh(e, "rule_change")
            latest = (e.versions() or [{}])[-1]
            live["version_outdated"] = bool(live.get("fingerprint") and live.get("fingerprint") != latest.get("fingerprint"))
            out.update({"live": live, "scope": e.meta("scope"), "profile": e.meta("profile"), "members": mem, "progress": prog,
                        "statuses": st, "answers": ans, "evidence": e.evidence(), "overrides": e.overrides(False),
                        "narrative": e.narrative(), "versions": e.versions()})
        return out

    @r.put("/engagements/{eid}/scope")
    def put_scope(eid: str, body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "edit_scope"))
        out = err(lambda: e.set_scope(body))
        refresh(e, "scope")
        return out

    @r.put("/engagements/{eid}/profile")
    def put_profile(eid: str, body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "edit_scope"))
        err(lambda: e.set_profile(body))
        refresh(e, "profile")
        return {"ok": True}

    @r.post("/engagements/{eid}/members")
    def add_member(eid: str, body: dict, authorization: str | None = Header(None), x_rma_link: str | None = Header(None)):
        a = actor(authorization, x_rma_link)
        if a["kind"] == "link" and body.get("role") not in ("respondent", "reviewer", "executive"):
            raise HTTPException(403, "client admins assign respondents, reviewers and executives only")
        err(lambda: pf.add_member(eid, body.get("email", ""), body.get("role", ""), body.get("sections") or [], a))
        out = {"ok": True}
        if body.get("role") in ("respondent", "executive", "reviewer", "client_admin") and body.get("link", True):
            tok = err(lambda: pf.create_link(eid, body["email"], body["role"], a, "report" if body["role"] == "executive" else "respond"))
            out["link"] = f"/rma#link={tok}"
            out["expires_hours"] = 72
            n = pf.invite(eid, body["email"], body["role"], public_url_getter() + out["link"], body.get("sections") or [])
            out["emailed"] = bool(n.get("sent"))
        return out

    @r.delete("/engagements/{eid}/members")
    def del_member(eid: str, email: str, role: str, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        err(lambda: pf.remove_member(eid, email, role, a))
        return {"ok": True}

    # ---------------------------------------------------------------- questions and responses
    @r.get("/engagements/{eid}/questions")
    def questions(eid: str, authorization: str | None = Header(None), x_rma_link: str | None = Header(None)):
        a = actor(authorization, x_rma_link)
        e = err(lambda: pf.scoped(eid, a, "respond"))
        allowed = e.allowed_sections()
        bank = R.load("questions")
        scope = e.meta("scope")
        doms = set(scope.get("domains") or [d["id"] for d in bank["domains"] if d["kind"] == "core"])
        for o in e.overrides():                               # consultant branching overrides change what is asked (UAT-13)
            if o["kind"] == "branching":
                (doms.add if o["value"] == "include" else doms.discard)(o["key"])
        tiers = set(scope.get("tiers") or [0, 1, 2, 3, 4])
        groups = []

        def add(section, title, qs):
            if allowed is None or section in allowed:
                groups.append({"section": section, "title": title, "questions": qs})
        add("profile", "Organisation profile", bank["tier0"])
        if 1 in tiers:
            for sub, qs in bank["tier1"].items():
                add(f"foundation:{sub}", f"Foundation - {sub}", qs)
        if 2 in tiers:
            for d in bank["domains"]:
                if d["id"] in doms:
                    add(f"domain:{d['id']}", d["name"], d["questions"])
        if 3 in tiers:
            for sub, qs in bank["tier3"].items():
                add(f"tier3:{sub}", f"Oversight - {sub}", qs)
        if 4 in tiers and e.meta("profile").get("0.14") != "none":      # FR-3.2.1 AI questions only when AI is used
            for sub, qs in bank["tier4"].items():
                if sub == "agentic" and "agentic" not in (e.meta("ai").get("t4", {}).get("4.2") or []):
                    qs = [q for q in qs if not q.get("condition")]
                add(f"ai:{sub}", f"AI risk - {sub}", qs)
        ans = e.answers()
        st = e.statuses()
        mine = {q for g in groups for q in (x["id"] for x in g["questions"])}
        pre = e.meta("prefill").get("answers") or {}
        return {"anchors": bank.get("anchors"), "groups": groups, "prefill": {k: v for k, v in pre.items() if k in mine},
                "answers": {k: v for k, v in ans.items() if k in mine}, "statuses": {k: v for k, v in st.items() if k in mine}}

    @r.post("/engagements/{eid}/responses")
    def respond(eid: str, body: dict, authorization: str | None = Header(None), x_rma_link: str | None = Header(None)):
        a = actor(authorization, x_rma_link)
        e = err(lambda: pf.scoped(eid, a, "respond"))
        out = {}
        for item in (body.get("items") or [])[:200]:
            q = str(item.get("qid", ""))
            if q not in SEC:
                raise HTTPException(422, f"unknown question {q}")
            if item.get("na") and q not in NA_OK:
                raise HTTPException(422, f"N/A is not allowed for {q}")
            if item.get("na") and len(str(item.get("rationale", "")).strip()) < 10:
                raise HTTPException(422, f"N/A for {q} needs a reason (at least 10 characters)")
            out[q] = err(lambda: e.respond(q, item.get("level"), item.get("rationale", ""), sec_of, bool(item.get("na"))))
        live = refresh(e, "response")
        return {"saved": out, "live": {k: live.get(k) for k in ("stale", "provisional")} if e.can("view") else {}}

    @r.post("/engagements/{eid}/submit")
    def submit(eid: str, body: dict, authorization: str | None = Header(None), x_rma_link: str | None = Header(None)):
        a = actor(authorization, x_rma_link)
        e = err(lambda: pf.scoped(eid, a, "respond"))
        qs = body.get("qids") or [q for q in e.answers() if (e.allowed_sections() is None or sec_of(q) in e.allowed_sections())]
        return {"submitted": err(lambda: e.submit(qs, sec_of))}

    @r.post("/engagements/{eid}/review")
    def review(eid: str, body: dict, authorization: str | None = Header(None), x_rma_link: str | None = Header(None)):
        a = actor(authorization, x_rma_link)
        e = err(lambda: pf.scoped(eid, a, "review"))
        return {"status": err(lambda: e.review(str(body.get("qid")), str(body.get("decision")), str(body.get("comment", ""))))}

    # ---------------------------------------------------------------- evidence
    @r.post("/engagements/{eid}/evidence")
    async def evidence(eid: str, qid: str = Form(...), file: UploadFile = File(...), authorization: str | None = Header(None),
                       x_rma_link: str | None = Header(None)):
        a = actor(authorization, x_rma_link)
        e = err(lambda: pf.scoped(eid, a, "evidence_upload"))
        data = await file.read(exports_limit())
        return err(lambda: e.add_evidence(qid, file.filename or "file", data, sec_of))

    @r.post("/engagements/{eid}/evidence/{ev}/review")
    def ev_review(eid: str, ev: str, body: dict, authorization: str | None = Header(None), x_rma_link: str | None = Header(None)):
        a = actor(authorization, x_rma_link)
        e = err(lambda: pf.scoped(eid, a, "evidence_review"))
        return {"review": err(lambda: e.review_evidence(ev, str(body.get("state"))))}

    @r.get("/engagements/{eid}/evidence/{ev}")
    def ev_get(eid: str, ev: str, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "view"))
        name, data = err(lambda: e.evidence_file(ev))
        return Response(data, media_type="application/octet-stream",
                        headers={"Content-Disposition": f'attachment; filename="{ev}{name[name.rfind("."):]}"'})

    # ---------------------------------------------------------------- overrides, narrative
    @r.post("/engagements/{eid}/overrides")
    def override(eid: str, body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "override"))
        oid = err(lambda: e.add_override(str(body.get("kind")), str(body.get("key")), body.get("value"), str(body.get("rationale", ""))))
        refresh(e, "override")
        return {"id": oid}

    @r.post("/engagements/{eid}/branding")
    async def branding(eid: str, consultant_name: str | None = Form(None), client_logo: UploadFile | None = File(None),
                       consultant_logo: UploadFile | None = File(None), authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "edit_scope"))
        logos = {k: (await f.read(1024 * 1024 + 1)) for k, f in (("client_logo", client_logo), ("consultant_logo", consultant_logo)) if f}
        b = err(lambda: e.set_branding(consultant_name, logos))
        return {"branding": b}

    @r.delete("/engagements/{eid}/overrides/{oid}")
    def del_override(eid: str, oid: int, body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "override"))
        err(lambda: e.remove_override(oid, str(body.get("rationale", ""))))
        refresh(e, "override")
        return {"ok": True}

    @r.post("/engagements/{eid}/narrative")
    def narrative(eid: str, body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "narrative"))
        return {"seq": err(lambda: e.set_narrative(str(body.get("section")), str(body.get("text", "")), bool(body.get("ai_drafted"))))}

    @r.post("/engagements/{eid}/assist/narrative")
    def assist_narrative(eid: str, body: dict, authorization: str | None = Header(None)):
        """FR-3.15.2 / 3.15.4: AI draft from THIS engagement's stored version only; saved as AI-drafted, needs approval,
        never changes scores or phases (BR-06); refused when the engagement opted out; every call audit-logged."""
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "narrative"))
        if e.row.get("ai_opt_out"):
            e.log("ai.refused_opt_out", "narrative")
            raise HTTPException(403, "AI assistance is switched off for this engagement")
        v = e.version()
        if not v:
            raise HTTPException(409, "compute a version first")
        res = v["result"]
        gid = {g["id"]: g for g in res["gaps"]}
        section = str(body.get("section") or "executive_summary")
        brief = {"title": f"Risk maturity narrative ({section}) for {e.row['client']}",
                 "problem": f"Draft the '{section}' section of a risk maturity report. A consultant reviews and approves it.",
                 "context": (f"Posture {res['scores']['posture']['score']}/5, provisional {res['scores']['posture']['provisional']}.\n"
                             + "\n".join(f"- {d['name']}: {d['score']} (target {d['target']})" for d in res["scores"]["domains"].values())
                             + "\nTop gaps:\n" + "\n".join(f"- {gid[g]['control']} ({gid[g]['current']} -> {gid[g]['target']}, phase {gid[g]['phase']})"
                                                               for g in res["top10"])),
                 "constraints": ["use only the figures given", "do not change or propose different scores or phases", "plain language"],
                 "required_outputs": [section], "audience": "client executives", "attachments": {}}
        if assist is None:
            raise HTTPException(503, "AI assistant not configured")
        out = assist(brief, bool(e.row.get("ai_cloud_ok")))
        e.log("ai.interaction", f"narrative:{section}", after={"route": out.get("route"), "model": out.get("model"),
                                                               "run_id": out.get("run_id"), "ok": bool(out.get("text"))})
        if not out.get("text"):
            raise HTTPException(503, out.get("error") or "AI assistant unavailable (model route offline)")
        seq = e.set_narrative(section, out["text"], ai_drafted=True)
        return {"seq": seq, "ai_drafted": True, "approved": False, "model": out.get("model"), "route": out.get("route")}

    @r.put("/engagements/{eid}/ai_policy")
    def ai_policy(eid: str, body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        return err(lambda: pf.set_ai_policy(eid, a, body.get("opt_out"), body.get("cloud_ok")))

    @r.post("/engagements/{eid}/narrative/{section}/approve")
    def narrative_ok(eid: str, section: str, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        err(lambda: pf.scoped(eid, a, "narrative_approve").approve_narrative(section))
        return {"ok": True}

    # ---------------------------------------------------------------- compute, versions, trend
    def ctx_for(e) -> dict:
        prof = e.meta("profile")
        ai = e.meta("ai")
        ans = {q: {"level": v["level"], "na": v["na"], "rationale": v["rationale"], "converted": v["converted"]}
               for q, v in e.answers().items() if SEC.get(q) != "profile"}
        tier0 = {q: v["level"] for q, v in e.answers().items() if SEC.get(q) == "profile" and v["level"] is not None}
        return {"profile": {**prof, **{k: v for k, v in tier0.items() if k not in prof}}, "answers": ans, "scope": e.meta("scope"),
                "overrides": e.overrides(), "usecases": ai.get("usecases", []), "t4": ai.get("t4", {}),
                "dependencies": e.meta("plan").get("dependencies", []), "pins": e.meta("plan").get("pins", []),
                "gap_fields": e.meta("plan").get("gap_fields", {}),
                "dismissed_warnings": e.meta("plan").get("dismissed", [])}

    def refresh(e, trigger: str) -> dict:
        """FR-3.9.4: recompute the live result on every input change (response, override, scope, profile, AI, plan);
        on failure keep the last live result and flag it stale (R8 lock stale-on-failure)."""
        t0 = time.time()
        try:
            res = core.compute(ctx_for(e))
            live = {"fingerprint": res["fingerprint"], "posture": res["scores"]["posture"]["score"],
                    "provisional": res["scores"]["posture"]["provisional"], "gaps": len(res["gaps"]),
                    "at": time.time(), "stale": False, "trigger": trigger, "ms": round((time.time() - t0) * 1000)}
        except Exception as ex:  # noqa: BLE001
            live = {**e.meta("live"), "stale": True, "error": type(ex).__name__, "trigger": trigger}
        e.set_meta("live", live)
        e.log("recompute", trigger, after={k: live.get(k) for k in ("fingerprint", "stale", "ms")})
        return live

    @r.post("/engagements/{eid}/compute")
    def compute(eid: str, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "compute"))
        res = core.compute(ctx_for(e))
        n = e.save_version(res)
        return {"version": n, "result": res}

    @r.put("/engagements/{eid}/ai")
    def put_ai(eid: str, body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "edit_scope"))
        e.set_meta("ai", {"usecases": list(body.get("usecases") or [])[:200], "t4": dict(body.get("t4") or {})})
        e.log("ai_inventory.change", "ai")
        refresh(e, "ai_inventory")
        return {"ok": True}

    @r.put("/engagements/{eid}/plan")
    def put_plan(eid: str, body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "override"))
        deps, pins, dis, gf = body.get("dependencies") or [], body.get("pins") or [], body.get("dismissed") or [], body.get("gap_fields") or {}
        if not all(isinstance(d, list) and len(d) == 2 and all(isinstance(x, str) for x in d) for d in deps):
            raise HTTPException(422, "dependencies are [dependent gap id, prerequisite gap id] pairs")
        if not all(isinstance(p, str) for p in pins) or len(pins) > 10:
            raise HTTPException(422, "pins are up to 10 gap ids")
        for d in dis:                                          # FR-3.7.4 dismissing a warning needs a reason
            if not isinstance(d, dict) or not d.get("id") or len(str(d.get("reason", "")).strip()) < 10:
                raise HTTPException(422, "each dismissed warning needs id and a reason of at least 10 characters")
        if not isinstance(gf, dict):
            raise HTTPException(422, "gap_fields maps gap id to {owner, effort, due}")
        for k, v in gf.items():
            if not isinstance(v, dict) or len(str(v.get("owner", ""))) > 200 or (v.get("effort") not in (None, "", "S", "M", "L", "XL")):
                raise HTTPException(422, f"gap_fields.{k}: owner up to 200 characters, effort S/M/L/XL")
            if v.get("due"):
                try:
                    from datetime import date as _d
                    _d.fromisoformat(str(v["due"]))
                except ValueError:
                    raise HTTPException(422, f"gap_fields.{k}.due must be a date YYYY-MM-DD") from None
        old = e.meta("plan")
        e.set_meta("plan", {**old, **{k: body[k] for k in ("dependencies", "pins", "dismissed", "gap_fields") if k in body}})
        e.log("plan.change", "plan", after=body)
        refresh(e, "plan")
        return {"ok": True}

    @r.get("/engagements/{eid}/versions/{n}")
    def version(eid: str, n: int, authorization: str | None = Header(None), x_rma_link: str | None = Header(None)):
        a = actor(authorization, x_rma_link)
        e = err(lambda: pf.scoped(eid, a, "view_report"))
        v = e.version(n if n > 0 else None)
        if not v:
            raise HTTPException(404, "no version yet")
        e.log("report.view", f"v{v['n']}")
        return v

    @r.get("/engagements/{eid}/compare")
    def compare(eid: str, a_: int = 0, b: int = 0, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "view"))
        vs = [e.version(n) for n in (a_, b)]
        if not all(vs):
            raise HTTPException(404, "version not found")
        return exports.trend(vs)

    @r.get("/engagements/{eid}/trend")
    def trend(eid: str, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "view"))
        chain, cur = [], e
        vs = [e.version(v["n"]) for v in e.versions()]
        prior = e.row.get("prior")
        while prior:                                          # versions of earlier engagements in the chain, if accessible
            try:
                pe = pf.scoped(prior, a, "view")
            except (Forbidden, NotFound):
                break
            chain = [pe.version(v["n"]) for v in pe.versions()] + chain
            prior = pe.row.get("prior")
        return exports.trend(chain + vs)

    @r.post("/engagements/{eid}/reassess")
    def reassess(eid: str, authorization: str | None = Header(None)):
        """FR-3.14.3: new engagement linked to the prior one, prior responses pre-filled, prior versions kept."""
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "edit_scope"))
        row = e.row
        new = err(lambda: pf.create_engagement(a, client=row["client"], sector=row["sector"], kind="re-assessment",
                                               confidentiality=row["confidentiality"], residency=row["residency"], prior=eid,
                                               profile=e.meta("profile"), scope={k: v for k, v in e.meta("scope").items() if k != "version"}))
        ne = pf.scoped(new, a, "respond")
        n = 0
        for q, v in e.answers().items():
            ne.respond(q, v["level"], f"[prefilled from {eid}] {v['rationale']}", sec_of, v["na"], v["converted"]); n += 1
        ne.set_meta("prefill", {"from": eid, "answers": {q: v["level"] for q, v in e.answers().items()}})
        ne.log("reassess.prefill", eid, after={"prefilled": n})
        return {"id": new, "prefilled": n}

    # ---------------------------------------------------------------- exports
    @r.get("/engagements/{eid}/export/{fmt}")
    def export(eid: str, fmt: str, version: int = 0, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "export"))
        v = e.version(version or None)
        if not v:
            raise HTTPException(409, "compute a version first")
        res, n = v["result"], v["n"]
        fn = {"gaps.xlsx": lambda: exports.gaps_xlsx(res, eid, n), "gaps.csv": lambda: exports.gaps_csv(res),
              "gaps.json": lambda: exports.gaps_json(res, eid, n), "roadmap.xlsx": lambda: exports.roadmap_xlsx(res, eid),
              "roadmap.xml": lambda: exports.msp_xml(res, eid), "gantt.pdf": lambda: exports.gantt_pdf(res, eid),
              "report.docx": lambda: exports.report_docx(res, e.row, n, e.narrative(for_report=True), e.branding()),
              "report.pdf": lambda: exports.report_pdf(res, e.row, n, e.narrative(for_report=True), e.branding())}.get(fmt)
        if not fn:
            raise HTTPException(404, "unknown format")
        data = fn()
        e.log("export", fmt, after={"version": n, "bytes": len(data)})
        return Response(data, media_type=MIME[fmt], headers={"Content-Disposition": f'attachment; filename="{eid}-v{n}-{fmt}"'})

    # ---------------------------------------------------------------- audit, retention, erasure
    @r.get("/engagements/{eid}/audit")
    def audit(eid: str, action: str | None = None, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        err(lambda: pf.scoped(eid, a, "audit"))
        return {"items": pf.audit_rows(eid=eid, action=action)}

    @r.get("/engagements/{eid}/audit.csv")
    def audit_csv(eid: str, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        e = err(lambda: pf.scoped(eid, a, "audit"))
        e.log("audit.export", "csv")
        return Response(pf.audit_csv(eid), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{eid}-audit.csv"'})

    @r.post("/audit/prune")
    def audit_prune(body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        if a["role"] != "admin":
            raise HTTPException(403, "admin only")
        try:
            days = int(body.get("older_than_days") or 3650)
        except (TypeError, ValueError):
            raise HTTPException(422, "older_than_days must be a whole number") from None
        if days < 30:
            raise HTTPException(422, "keep at least 30 days of audit log")
        return pf.prune_audit(days, a["email"])

    @r.post("/retention/sweep")
    def retention_sweep(body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        return err(lambda: pf.sweep_retention(a, bool(body.get("confirm"))))

    @r.get("/audit/verify")
    def audit_verify(authorization: str | None = Header(None)):
        a = actor(authorization, None)
        if a["role"] != "admin":
            raise HTTPException(403, "admin only")
        return pf.verify_audit()

    @r.post("/engagements/{eid}/legal_hold")
    def hold(eid: str, body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        err(lambda: pf.set_legal_hold(eid, bool(body.get("hold")), a))
        return {"ok": True}

    @r.post("/engagements/{eid}/erase")
    def erase(eid: str, body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        return err(lambda: pf.erase_engagement(eid, a, str(body.get("reason", "")), bool(body.get("confirm"))))

    @r.post("/erase_person")
    def erase_person(body: dict, authorization: str | None = Header(None)):
        a = actor(authorization, None)
        return err(lambda: pf.erase_person(str(body.get("email", "")), a, str(body.get("reason", ""))))

    @r.get("/retention/due")
    def retention_due(authorization: str | None = Header(None)):
        a = actor(authorization, None)
        if a["role"] != "admin":
            raise HTTPException(403, "admin only")
        return {"items": pf.retention_due()}

    @r.get("/config/{store}")
    def get_config(store: str, x_admin_token: str | None = Header(None)):
        if not x_admin_token or not hmac.compare_digest(x_admin_token, admin_token_getter()):
            raise HTTPException(401, "admin token required")
        if store not in R.STORES:
            raise HTTPException(404, "unknown store")
        return R.load(store)

    @r.put("/config/{store}")
    def put_config(store: str, body: dict, test: bool = False, x_admin_token: str | None = Header(None)):
        """No-code config edit with test mode: test=true validates and previews without saving (FR-3.16)."""
        if not x_admin_token or not hmac.compare_digest(x_admin_token, admin_token_getter()):
            raise HTTPException(401, "admin token required")
        if store not in R.STORES:
            raise HTTPException(404, "unknown store")
        from .validate import validate_store
        errs = validate_store(store, body)
        if test or errs:
            return {"valid": not errs, "errors": errs, "saved": False}
        before = R.versions().get(store)
        doc = err(lambda: R.save(store, body, "admin-token"))
        pf.audit("admin-token", "config.change", store, before={"version": before}, after={"version": doc["version"]})
        pf.config_changed_at = time.time()                    # FR-3.9.4 rule change: live results older than this are stale
        return {"valid": True, "saved": True, "version": doc["version"]}

    return r


def exports_limit() -> int:
    from .store import EVIDENCE_MAX
    return EVIDENCE_MAX + 1
