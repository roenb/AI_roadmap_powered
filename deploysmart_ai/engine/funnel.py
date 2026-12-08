"""Front door of the site and the extras of the Business Risk Starter ("risk").

Everything here is deterministic and offline. The server decides where a visitor goes next
(the browser only shows the choices), the same way the suite plan is server-owned.

  route(stage, concern)      where to send a visitor who says how far along they are
  risk_extras(res, answers)  who-map, owner flags, maturity level and next assessments for a finished risk check
  risk_profile(row)          the language-neutral export Smart Enterprise reads (schema deploysmart.risk-profile/1)
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

STARTER = "risk"
STAGES = ("not_started", "started", "running")
CONCERNS = ("governance", "security", "sovereignty", "innovation", "readiness")
SCHEMA = "deploysmart.risk-profile/1"

# Maturity level of the risk starter, the same three levels as TACT 1.0 / 1.5 (proposed thresholds on the 0-100 score).
LEVELS = ((40, 0, "ad_hoc"), (70, 1, "foundational"), (101, 2, "operational"))
# Which focused assessment tells most about a weak starter dimension.
DIM_NEXT = {"rk_access": "security", "rk_systems": "security", "rk_data": "sovereignty",
            "rk_response": "governance", "rk_ai": "governance"}
WEAK = 70.0          # a dimension below this earns a follow-on suggestion
READY = 60.0         # overall score from which the general AI readiness check is the natural next step


def href(assessment: str) -> str:
    return "#/assess" if assessment == "readiness" else f"#/suite/{assessment}"


def route(stage: str | None, concern: str | None = None) -> dict:
    """not started (or anything unknown) -> the starter; started / running -> a focused assessment,
    asking for the concern first when it is not known yet."""
    stage = stage if stage in STAGES else "not_started"
    concern = concern if concern in CONCERNS else None
    if stage == "not_started":
        return {"stage": stage, "path": "starter", "assessment": STARTER, "href": href(STARTER)}
    if concern is None:
        return {"stage": stage, "path": "choose", "assessment": None, "href": None,
                "options": [{"concern": c, "assessment": c, "href": href(c)} for c in CONCERNS]}
    return {"stage": stage, "path": "focused", "concern": concern, "assessment": concern, "href": href(concern)}


def clean_entry(v) -> dict | None:
    """What the visitor chose at the front door, kept with the submission (enums only, nothing free-text)."""
    if not isinstance(v, dict) or v.get("stage") not in STAGES:
        return None
    out = {"stage": v["stage"]}
    if v.get("concern") in CONCERNS:
        out["concern"] = v["concern"]
    return out


def level_of(overall: float) -> tuple[int, str]:
    for ceil, n, name in LEVELS:
        if overall < ceil:
            return n, name
    return 2, "operational"


def who_map(answers: dict) -> list[dict]:
    """For each question of the starter, the level of ownership the person named (0 nobody ... 4 named + deputy).
    Unanswered questions count as 0, as in the scoring."""
    from . import suite
    d = suite.assessment(STARTER)
    return [{"qid": q["id"], "dimension": dim["id"], "level": int(max(0, min(4, (answers or {}).get(q["id"], 0) or 0)))}
            for dim in d["dimensions"] for q in dim["questions"]]


def next_steps(res: dict, followups: dict | None = None) -> dict:
    """Which assessments to take next, weakest dimension first, at most three, never the starter itself."""
    dims = sorted(res.get("dimensions", []), key=lambda x: (x["score"], x["id"]))
    out, seen = [], set()
    ai_started = (followups or {}).get("fu_rk_ai") == "yes"
    overall = float(res.get("overall") or 0)
    if overall >= READY:
        out.append({"assessment": "readiness", "because": "overall"}); seen.add("readiness")
    for dm in dims:
        a = DIM_NEXT.get(dm["id"])
        if a and a not in seen and dm["score"] < WEAK:
            out.append({"assessment": a, "because": dm["id"]}); seen.add(a)
    if ai_started and "governance" not in seen and overall < READY:
        out.append({"assessment": "governance", "because": "fu_rk_ai"}); seen.add("governance")
    if not out:
        out.append({"assessment": "readiness", "because": "overall"})
    level, name = level_of(overall)
    return {"level": level, "level_name": name, "ready_for_ai": overall >= READY, "fix_first": overall < 40,
            "ai_started": True if ai_started else (False if (followups or {}).get("fu_rk_ai") in ("no",) else None),
            "assessments": out[:3]}


def risk_extras(res: dict, answers: dict, followups: dict | None = None) -> dict:
    wm = who_map(answers)
    lv = [x["level"] for x in wm]
    return {"who_map": wm,
            "owner_flags": {"unowned": sum(v == 0 for v in lv), "single_person": sum(v == 1 for v in lv),
                            "informal": sum(v == 2 for v in lv), "named": sum(v >= 3 for v in lv),
                            "with_deputy": sum(v == 4 for v in lv), "questions": len(lv)},
            "next_steps": next_steps(res, followups)}


def risk_profile(a: dict) -> dict | None:
    """Language-neutral export of a finished risk check for Smart Enterprise (integration API). None for other kinds."""
    p = a.get("profile") or {}
    if p.get("assessment") != STARTER:
        return None
    res = a.get("result") or {}
    ex = {k: res.get(k) for k in ("who_map", "owner_flags", "next_steps")}
    if not all(ex.values()):
        ex = risk_extras(res, a.get("answers") or {}, p.get("followups") or {})
    nx = ex["next_steps"]
    return {"schema": SCHEMA, "version": "1", "assessment": STARTER, "assessment_version": res.get("version"),
            "overall": res.get("overall"), "level": nx["level"], "level_name": nx["level_name"],
            "dimensions": [{"id": x["id"], "score": x["score"]} for x in res.get("dimensions", [])],
            "who_map": ex["who_map"], "owner_flags": ex["owner_flags"],
            "ai_started": nx.get("ai_started"), "next": nx["assessments"], "entry": p.get("entry"),
            "followups": {k: v for k, v in (p.get("followups") or {}).items() if k.startswith("fu_rk_")},
            "size_band": (p.get("suite") or {}).get("size_band"), "industry": p.get("industry")}


def make_router() -> APIRouter:
    r = APIRouter(prefix="/api/funnel", tags=["funnel"])

    @r.get("")
    def definition():
        return {"starter": STARTER, "stages": [{"id": s, "path": route(s)["path"]} for s in STAGES],
                "concerns": [{"id": c, "href": href(c)} for c in CONCERNS]}

    @r.post("/route")
    async def pick(request: Request):
        body = await request.body()
        if len(body) > 2048:
            raise HTTPException(413, "request too large")
        try:
            import json
            data = json.loads(body or b"{}")
        except ValueError as e:
            raise HTTPException(400, "body must be JSON") from e
        if not isinstance(data, dict):
            raise HTTPException(400, "body must be a JSON object")
        return route(str(data.get("stage") or ""), str(data.get("concern") or "") or None)

    return r
