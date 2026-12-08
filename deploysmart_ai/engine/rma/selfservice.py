"""Self-service "roadmap and readiness" add-on (v1.4.0): AI journey stage, component solution and savings for the
public readiness form and the five suite assessments. Deterministic; never blocks the report (callers catch errors).

analyse(kind, profile, answers, result) -> {
  journey:  stage, track (A / A+ / B / C) and the criteria that decided it,
  solution: catalogue modules grouped by roadmap phase, each tied to the weak answers it addresses,
  savings:  estimate for the SaaS the customer selected or confirmed (see savings.py),
  benchmark: industry comparison or an explicit "no benchmark yet",
  deliverables: what the engagement delivers on this track (documentation only, or documentation + installation)
}
"""
from __future__ import annotations

from . import benchmarks as B
from . import journey as J
from . import rules as R
from . import savings as SV

KNOWS = ("yes", "partly", "no")
CURRENCIES = ("EUR", "USD", "GBP", "CHF")
REGION_CCY = {"EU": "EUR", "CH": "CHF", "UK": "GBP"}
MAX_SPEND = 10_000_000

DELIVERABLES = {
    "A": ["ai_policy_pack", "protocols", "obligation_register", "solution_selection", "roadmap"],
    "A+": ["ai_policy_pack", "protocols", "solution_selection", "pilot_plan", "roadmap"],
    "B": ["roadmap", "component_bundle", "installation_plan", "phase1_modules", "training"],
    "C": ["assurance_review", "automation", "cost_optimisation", "monitoring"],
}


def replaceable_saas() -> list[dict]:
    """SaaS plans a catalogue module can replace - the only ones the forms offer for the savings estimate."""
    repl = {pid for m in R.load("modules")["modules"] for pid in m.get("replaces", [])}
    return [{"id": x["id"], "product": x["product"], "plan": x["plan"], "unit": x["unit"], "tool_ids": x.get("tool_ids", [])}
            for x in R.load("saas_prices")["prices"] if x["id"] in repl]


def clean_fields(p: dict | None) -> dict:
    """Journey/savings fields accepted from a submitted profile. Unknown values are dropped, never guessed."""
    p = dict(p or {})
    out = {}
    js = p.get("journey_stage")
    if js in J.STAGES:
        out["journey_stage"] = js
    if p.get("knows_solution") in KNOWS:
        out["knows_solution"] = p["knows_solution"]
    price_ids = {x["id"] for x in R.load("saas_prices")["prices"]}
    conf = [x for x in (p.get("saas_confirmed") or []) if x in price_ids]
    if conf:
        out["saas_confirmed"] = sorted(set(conf))[:30]
    spend = {}
    for k, v in (p.get("saas_spend") or {}).items():
        if k not in price_ids:
            continue
        try:
            f = float(v)
        except (TypeError, ValueError):
            continue
        if 0 <= f <= MAX_SPEND:
            spend[k] = round(f, 2)
    if spend:
        out["saas_spend"] = spend
    if p.get("spend_currency") in CURRENCIES:
        out["spend_currency"] = p["spend_currency"]
    try:
        emp = int(p.get("employees"))
        if 1 <= emp <= 10_000_000:
            out["employees"] = emp
    except (TypeError, ValueError):
        pass
    try:
        seats = int(p.get("seats"))
        if 1 <= seats <= 1_000_000:
            out["seats"] = seats
    except (TypeError, ValueError):
        pass
    return out


def _signals_suite(profile: dict, result: dict) -> dict:
    sp = profile.get("suite") or {}
    lvl = round(float(result.get("overall") or 0) / 20, 2)          # 0-100 -> 0-5 (proxy)
    uses = set(sp.get("ai_uses") or [])
    production = sp.get("ai_role") in ("provider", "both") or bool(uses & {"chatbot", "credit", "hr", "essential", "biometrics", "safety"})
    src = f"overall {result.get('assessment', 'suite')} score / 20 (proxy)"
    return {"policy": lvl, "accountability": lvl, "inventory": lvl, "monitoring": lvl, "incidents": lvl,
            "in_use": bool(uses) or sp.get("ai_role") not in (None, "none"), "production": production,
            "scaled": production and lvl >= 4,
            "_sources": {k: src for k in ("policy", "accountability", "inventory", "monitoring", "incidents")}
            | {"in_use": "AI uses / AI role", "production": "AI role / customer-facing uses", "scaled": "production and score >= 80"},
            "proxy": True}


def _weak_items(kind: str, answers: dict, result: dict) -> list[dict]:
    """Weak answers or recommendations as (key, title, phase) - the input of module mapping."""
    out = []
    for r in result.get("recommendations") or []:
        out.append({"key": r.get("id"), "title": r.get("title") or r.get("id"), "phase": int(r.get("phase") or 2),
                    "dimension": r.get("dimension")})
    return out


def solution(kind: str, answers: dict, result: dict, track: str) -> dict:
    mods = {m["id"]: m for m in R.load("modules")["modules"]}
    smap = R.load("modules").get("selfservice_map") or {}
    by_mod: dict[str, dict] = {}
    weak = _weak_items(kind, answers, result)
    for w in weak:
        mids = (smap.get("readiness") or {}).get(w["key"], []) if kind == "readiness" else (smap.get("suite") or {}).get(kind, [])
        for mid in mids:
            if mid not in mods:
                continue
            e = by_mod.setdefault(mid, {"module": mid, "name": mods[mid]["name"], "description": mods[mid]["description"],
                                        "phase": w["phase"], "addresses": [], "availability": mods[mid].get("availability"),
                                        "install_days": mods[mid].get("install_days"),
                                        "dependencies": mods[mid].get("dependencies", []),
                                        "i18n": mods[mid].get("i18n") or {}})
            e["phase"] = min(e["phase"], w["phase"])
            if all(x["key"] != w["key"] for x in e["addresses"]):
                e["addresses"].append({"key": w["key"], "title": w["title"]})
    for e in by_mod.values():                              # a prerequisite never lands after what needs it
        for dep in e["dependencies"]:
            if dep in by_mod and by_mod[dep]["phase"] > e["phase"]:
                by_mod[dep]["phase"] = e["phase"]
    phases = {str(p): sorted([e for e in by_mod.values() if e["phase"] == p], key=lambda e: e["module"]) for p in (1, 2, 3, 4)}
    install = track in ("B", "C")
    return {"modules": sorted(by_mod.values(), key=lambda e: (e["phase"], e["module"])), "by_phase": phases,
            "mode": "documentation_and_installation" if install else "documentation_and_selection",
            "install_days": sum(e["install_days"] or 0 for e in by_mod.values()) if install else None,
            "catalogue_status": R.load("modules").get("status", "")}


def analyse(kind: str, profile: dict, answers: dict, result: dict, records: list | None = None) -> dict:
    jf = profile.get("journey") or {}
    sig = J.signals_from_readiness(answers) if kind == "readiness" else _signals_suite(profile, result)
    jr = J.assess(jf.get("journey_stage"), sig, jf.get("knows_solution"))
    sp = profile.get("suite") or {}
    tools = sp.get("tools") or profile.get("tools") or []
    employees = jf.get("employees") or sp.get("employees") or profile.get("employees")
    if employees in (None, "") and profile.get("size"):
        employees = _size_mid(profile.get("size"))
    sv = SV.estimate(tools=tools, confirmed=jf.get("saas_confirmed"), spend=jf.get("saas_spend"),
                     employees=employees, seats=jf.get("seats"),
                     spend_currency=jf.get("spend_currency") or REGION_CCY.get(sp.get("region") or profile.get("region"), "USD"))
    dims = {d["id"]: d.get("score") for d in (result.get("dimensions") or [])}
    sector = sp.get("industry") or profile.get("industry") or "Other"
    size = sp.get("size_band") or profile.get("size") or ""
    bench = B.compare(dims, sector, size, records, key=(lambda r: r.get("dims")) if records else None)
    return {"schema": "deploysmart.rma.selfservice/1", "config": R.versions(), "journey": jr,
            "solution": solution(kind, answers, result, jr["track"]), "savings": sv, "benchmark": bench,
            "deliverables": DELIVERABLES[jr["track"]]}


def peer_records(store, aid: str, kind: str, limit: int = 2000) -> list[dict]:
    """Completed assessments of the same kind (current one excluded) as benchmark records: sector, size, dims."""
    out, seen = [], set()
    for a in store.list(limit):
        if a.get("id") == aid or a.get("status") not in ("done", "review"):
            continue
        p, r = a.get("profile") or {}, a.get("result") or {}
        if p.get("assessment", "readiness") != kind or not r.get("dimensions"):
            continue
        sp = p.get("suite") or {}
        org = str(a.get("company") or a.get("email") or a.get("id")).strip().lower()
        if org in seen:                                       # newest assessment per organisation only
            continue
        seen.add(org)
        out.append({"sector": sp.get("industry") or p.get("industry") or "Other", "size": sp.get("size_band") or p.get("size") or "",
                    "dims": {d["id"]: d.get("score") for d in r["dimensions"]}})
    return out


def _size_mid(size: str):
    """Readiness size band '50-249' -> midpoint used only for the seat estimate (stated as an assumption)."""
    s = str(size).replace(",", "").replace("+", "-")
    parts = [x for x in s.split("-") if x.strip().isdigit()]
    if not parts:
        return None
    nums = [int(x) for x in parts]
    return (nums[0] + nums[1]) // 2 if len(nums) == 2 else nums[0]
