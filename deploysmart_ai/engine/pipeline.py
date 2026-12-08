"""The launch flow for one assessment:
ingest -> score -> route -> governed council -> PDF -> email + review-call invite.
Each stage writes an event the UI streams live. A failure in the council or email never loses the report."""
from __future__ import annotations

import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from . import __version__, cost, i18n, inference, ingest, mailer, report, scoring, suite
from .suite import l10n as suite_l10n
from .suite import iaiso5
from . import funnel
from .rma import selfservice as rma_ss
from .config import Settings
from .store import Store

_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="assess")
FILE_STEMS = {"security": "AI-Security-Maturity", "sovereignty": "Sovereign-AI-Fit",
              "governance": "AI-Governance-Maturity", "innovation": "Innovation-Culture"}


HOOKS: list = []          # called with (aid) once the report PDF exists (the CRM outbox registers here)


def submit(s: Settings, store: Store, aid: str) -> None:
    _pool.submit(run, s, store, aid)


def run(s: Settings, store: Store, aid: str) -> None:
    a = store.get(aid)
    if not a:
        return
    lang = i18n.norm((a.get("profile") or {}).get("lang"))
    E = lambda k, **kw: i18n.tr(lang, f"ev.{k}", **kw)  # noqa: E731
    ev = lambda stage, msg, data=None: store.event(aid, stage, msg, data)  # noqa: E731
    try:
        profile, answers = a["profile"], a["answers"]
        store.update(aid, status="running", stage="ingest")
        ev("ingest", E("reading"))
        files = []
        up = s.data_dir / "uploads" / aid
        manifest = {p.name: p for p in sorted(up.glob("*"))} if up.is_dir() else {}
        for stored_name, path in manifest.items():
            original = stored_name.split("__", 1)[-1]
            info = ingest.summarise(path, original)
            files.append(info)
            ev("ingest", E("read", file=original), {"file": original, "parsed": info.get("parsed"),
                                               "redactions": info.get("redactions", 0)})
        store.update(aid, files=files)
        if not files:
            ev("ingest", E("nodocs"))

        store.update(aid, stage="score")
        kind = profile.get("assessment", "readiness")
        if kind in suite.ASSESSMENT_IDS:
            res = suite.score(kind, profile.get("suite") or {}, answers, profile.get("followups") or {})
            res["dropped"] = sorted(set(res["dropped"]) | set(profile.get("dropped") or []))   # rejected at submit (G3)
            loc = suite_l10n.result(lang, res)
        else:
            res = scoring.score(answers, profile).to_dict()
            loc = i18n.result(lang, res)
        try:
            res["iaiso5"] = iaiso5.analyse(kind, profile, answers, profile.get("followups") or {})
        except Exception as e:  # noqa: BLE001 - the IAIso 5 view is an add-on; it never blocks the report
            res["iaiso5"] = None
            ev("score", f"IAIso 5 analysis skipped: {type(e).__name__}")
        try:
            res["journey_plan"] = rma_ss.analyse(kind, profile, answers, res, records=rma_ss.peer_records(store, aid, kind))
        except Exception as e:  # noqa: BLE001 - roadmap add-on; never blocks the report
            prev = (a.get("result") or {}).get("journey_plan")              # R8 lock stale-on-failure
            res["journey_plan"] = {**prev, "stale": True} if prev else None
            ev("score", f"Roadmap add-on skipped: {type(e).__name__}" + (" - previous result kept, marked stale" if prev else ""))
        if kind == "risk":
            try:
                res.update(funnel.risk_extras(res, answers, profile.get("followups") or {}))
            except Exception as e:  # noqa: BLE001 - the owner map is an add-on; it never blocks the report
                ev("score", f"Risk starter extras skipped: {type(e).__name__}")
        store.update(aid, result=res)
        ev("score", E("score", score=f"{res['overall']:.0f}", level=loc["level"]["name"]),
           {"overall": res["overall"], "dimensions": loc["dimensions"]})

        store.update(aid, stage="route")
        plan = inference.plan_route(s, profile.get("data_residency", "cloud_ok"))
        store.update(aid, route=plan)
        ev("route", E("route_" + plan["route"]),
           {"route": plan["route"], "reason": plan["reason"]})

        store.update(aid, stage="council")
        council = inference.CouncilOutcome(ran=False, route="offline", error=plan["reason"]).to_dict()
        if plan["route"] != "offline":
            ev("council", E("council_start"), {"model": s.lan_model if plan["route"] == "lan" else s.cloud_model})
            brief = inference.build_brief(profile, res, files, lang=lang)

            def on_event(rec):
                k = rec.get("kind")
                d = rec.get("data", {})
                if k == "view":
                    ev("council", E("view", who=i18n.council_name(lang, d.get("stakeholder") or "")), {"who": i18n.council_name(lang, d.get("stakeholder") or ""),
                                                                           "step": d.get("step_id"), "source": d.get("source")})
                elif k == "juror":
                    ev("council", E("juror", step=d.get("step_id")), {"step": d.get("step_id"),
                                                                         "status": d.get("synthesis_status")})
                elif k == "step.start":
                    ev("council", d.get("title", ""), {"step": d.get("step")})

            out = inference.run_readiness_council(s, plan, brief, on_event=on_event)
            council = out.to_dict()
            ev("council", E("council_done") if out.ran else E("council_unavail"),
               {"ran": out.ran, "quality": out.quality.get("grade"), "chain_ok": out.chain.get("ok"), "error": out.error[:200]})
        store.update(aid, council=council)
        try:
            c = cost.estimate(s, council["route"] if council.get("ran") else "offline", council.get("usage") or {},
                              council.get("model", ""))
        except Exception as e:  # noqa: BLE001 - costing must never block a customer's report
            c = {"usd": 0.0, "basis": f"cost estimate unavailable ({type(e).__name__})", "route": council.get("route")}
        store.update(aid, cost=c)

        store.update(aid, stage="report")
        ev("report", E("designing"))
        call = {}
        if a.get("call_start"):
            call = {"start_utc": a["call_start"], "display": mailer.describe_slot(s, a["call_start"], profile.get("timezone", ""), lang),
                    "minutes": s.call_minutes, "url": s.meeting_url}
        R = lambda k, **kw: i18n.tr(lang, f"report.{k}", **kw)  # noqa: E731
        prov = {
            "prov_engine": f"DeploySmart readiness engine {__version__}",
            "prov_generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "prov_language": i18n.bundle(lang)["meta"]["name"],
            "prov_route": f"{plan['route']} - {plan['reason']}",
            "prov_residency": R("res_local") if profile.get("data_residency") == "local_only" else R("res_cloud"),
            "prov_answered": R("answered_of", a=res["answered"], b=res["total"]),
        }
        if council.get("ran"):
            g = council.get("governance") or {}
            prov.update({
                "prov_model": council.get("model", ""),
                "prov_run": council.get("run_id", ""),
                "prov_quality": str((council.get("quality") or {}).get("grade", "")),
                "prov_gov": f"{g.get('engine', '')}, peak pressure {g.get('peak_pressure', '')}",
                "prov_audit": f"{(council.get('chain') or {}).get('events', '?')} events, hash chain "
                              + ("verified" if (council.get('chain') or {}).get("ok") else "NOT verified"),
                "prov_cost": f"${c['usd']:.4f} ({c['basis']})",
            })
        if files:
            prov["prov_redacted"] = str(sum(f.get("redactions", 0) for f in files))
        if lang != "en" and suite_l10n.review_status(lang).get("status") == "machine":
            prov["prov_translation"] = R("prov_translation_machine")
        pdf = s.data_dir / "reports" / f"{aid}.pdf"
        report.build_report(pdf, profile=profile, result=res, council=council, files=files,
                            meta={"brand": s.display_brand, "tagline": s.brand_tagline, "ref": aid.upper(), "call": call,
                                  "theme": s.theme, "flow": s.flow,
                                  "organizer": s.organizer_name, "provenance": prov}, lang=lang)
        lite = pdf.with_name(f"{aid}-lite.pdf")        # summary edition: what the customer gets until the full report is released
        try:
            report.build_report(lite, profile=profile, result=res, council=council, files=files,
                                meta={"brand": s.display_brand, "tagline": s.brand_tagline, "ref": aid.upper(), "call": call,
                                      "theme": s.theme, "flow": s.flow, "organizer": s.organizer_name, "provenance": prov, "lite": True}, lang=lang)
        except Exception as e:  # noqa: BLE001  the summary must never stop the full report from being delivered
            lite = None
            store.event(aid, "report", f"summary edition not built: {type(e).__name__}")
        store.update(aid, pdf=str(pdf), pdf_lite=str(lite) if lite else "")
        for hook in HOOKS:
            try:
                hook(aid)
            except Exception as e:  # noqa: BLE001  the customer's report never waits for a CRM
                store.event(aid, "crm", f"CRM hand-off not queued: {type(e).__name__}")
        ev("report", E("ready"), {"pages": _pages(pdf)})

        if s.send_mode == "review":
            store.update(aid, status="review", stage="review", email_status={"held": "waiting for admin approval"})
            ev("email", E("review"))
            return
        send(s, store, aid)
    except Exception as e:  # noqa: BLE001
        store.update(aid, status="failed", stage="failed", error=f"{type(e).__name__}: {e}")
        store.event(aid, "failed", i18n.tr(lang, "ev.failed"),
                    {"error": f"{type(e).__name__}: {str(e)[:300]}", "trace": traceback.format_exc()[-1500:]})


def send(s: Settings, store: Store, aid: str) -> dict:
    a = store.get(aid)
    profile = a["profile"]
    lang = i18n.norm(profile.get("lang"))
    res = (suite_l10n.result(lang, a["result"]) if (a["result"] or {}).get("assessment")
           else i18n.result(lang, a["result"]))
    store.update(aid, stage="email")
    ics = None
    call_display = ""
    if a.get("call_start"):
        ics = mailer.build_ics(s, start_utc=a["call_start"], attendee_name=profile.get("name", ""),
                               attendee_email=profile["email"], company=profile.get("company", ""), uid=aid, lang=lang,
                               title=res.get("assessment_title"))
        call_display = mailer.describe_slot(s, a["call_start"], profile.get("timezone", ""), lang)
    from pathlib import Path
    from . import reportgate
    _att, _is_lite = reportgate.customer_pdf(a, s)
    msg = mailer.build_message(s, to_name=profile.get("name", ""), to_email=profile["email"],
                               company=profile.get("company", ""), score=res["overall"], level=res["level"]["name"],
                               pdf_path=_att or Path(a["pdf"]), lite=_is_lite, call_display=call_display, ics=ics,
                               quick_wins=[q["title"] for q in res.get("quick_wins", [])],
                               report_url=f"{s.public_url}/?lang={lang}#/results/{aid}?t={a['token']}", lang=lang,
                               title=res.get("assessment_title"), file_stem=FILE_STEMS.get(res.get("assessment")))
    out = mailer.deliver(s, msg, aid)
    store.update(aid, email_status=out, status="done", stage="done")
    store.event(aid, "email", i18n.tr(lang, "ev.emailed", to=out["to"]) if out["sent"] else i18n.tr(lang, "ev.outbox"),
                {"gate": out["gate"], "sent": out["sent"], "smtp": out["smtp"]})
    store.event(aid, "done", i18n.tr(lang, "ev.done"))
    return out


def _pages(pdf) -> int:
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(pdf)).pages)
    except Exception:  # noqa: BLE001
        return 0
