"""AI journey stage (design note v1.4.0 section 2, arbitration R7 'journey-stage').

stage = min(self-declared, evidence stage + 1). The evidence stage is the highest stage whose criteria all hold
(stages are cumulative). A disagreement of 2 or more steps is shown to the reader and logged.
Every criterion is returned with its input, threshold and result, so the report can explain the stage.
"""
from __future__ import annotations

STAGES = ["explore", "document_plan", "pilot", "integrate", "scale"]          # S1..S5 (question 0.20 options)
TRACKS = {"A": "Roadmap & documentation", "A+": "Roadmap with pilots", "B": "Roadmap + installation together",
          "C": "Optimise"}
PRODUCTION_USE = {"own_ai_systems", "customer_facing_ai", "revenue_generating_ai"}
SCALED_USE = {"customer_facing_ai", "revenue_generating_ai"}

# Criteria per stage: (signal, threshold). Signals are 0-5 maturity levels, or booleans for "in_use"/"production"/"scaled".
CRITERIA = {
    2: [("policy_or_owner", 1)],
    3: [("policy", 2), ("in_use", True)],
    4: [("policy", 3), ("accountability", 3), ("inventory", 3), ("production", True)],
    5: [("monitoring", 3), ("incidents", 3), ("scaled", True)],
}


def stage_index(value) -> int | None:
    """'pilot' -> 3, 3 -> 3, None/unknown -> None."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)) and 1 <= int(value) <= 5:
        return int(value)
    s = str(value).strip()
    return STAGES.index(s) + 1 if s in STAGES else None


def _holds(signals: dict, key: str, thr) -> tuple[bool, object]:
    if key == "policy_or_owner":
        vals = [signals.get("policy"), signals.get("accountability")]
        got = max([v for v in vals if v is not None], default=None)
        return (got is not None and got >= thr), got
    v = signals.get(key)
    if isinstance(thr, bool):
        return bool(v) is thr, v
    return (v is not None and v >= thr), v


def evidence_stage(signals: dict) -> tuple[int, list]:
    """signals: policy, accountability, inventory, monitoring, incidents (0-5 or None) and in_use, production, scaled (bool)."""
    checks, stage = [], 1
    for st in (2, 3, 4, 5):
        ok_all = True
        for key, thr in CRITERIA[st]:
            ok, got = _holds(signals, key, thr)
            checks.append({"stage": st, "signal": key, "threshold": thr, "value": got, "met": ok,
                           "source": (signals.get("_sources") or {}).get(key, "")})
            ok_all = ok_all and ok
        if ok_all and stage == st - 1:
            stage = st
    return stage, checks


def track_for(stage: int, knows_solution: str | None) -> str:
    if stage <= 2:
        return "A"
    if stage == 3:
        return "B" if knows_solution == "yes" else "A+"
    if stage == 4:
        return "A+" if knows_solution == "no" else "B"
    return "C"


def assess(self_declared, signals: dict, knows_solution: str | None = None) -> dict:
    ev, checks = evidence_stage(signals)
    sd = stage_index(self_declared)
    if sd is None:
        stage, rule = ev, "no self-declared stage: evidence stage used"
    else:
        stage = min(sd, ev + 1)
        rule = f"min(self-declared S{sd}, evidence S{ev} + 1) = S{stage}"
    gap = (sd - ev) if sd is not None else 0
    track = track_for(stage, knows_solution)
    return {
        "stage": stage, "stage_key": STAGES[stage - 1], "self_declared": sd, "evidence_stage": ev,
        "rule": rule, "criteria": checks, "knows_solution": knows_solution,
        "disagreement": abs(gap) >= 2, "disagreement_steps": gap,
        "disagreement_direction": "self_higher" if gap >= 2 else ("evidence_higher" if gap <= -2 else ""),
        "track": track, "track_name": TRACKS[track],
        "installation_ready": track in ("B", "C"),
    }


# ------------------------------------------------------------------ signal builders
def signals_from_rma(profile: dict, levels: dict) -> dict:
    use = profile.get("0.14")
    return {"policy": levels.get("4.7"), "accountability": levels.get("4.8"), "inventory": levels.get("4.9"),
            "monitoring": levels.get("4.14"), "incidents": levels.get("4.17"),
            "in_use": use not in (None, "", "none"), "production": use in PRODUCTION_USE, "scaled": use in SCALED_USE,
            "_sources": {"policy": "4.7", "accountability": "4.8", "inventory": "4.9", "monitoring": "4.14",
                         "incidents": "4.17", "in_use": "0.14", "production": "0.14", "scaled": "0.14"}}


def _conv(v):
    """0-4 self-service answer -> 0-5 level (x 1.25)."""
    try:
        return round(max(0, min(4, int(v))) * 1.25, 2)
    except (TypeError, ValueError):
        return None


def signals_from_readiness(answers: dict) -> dict:
    """Self-service readiness (0-4) -> journey signals. Proxies are named in _sources and flagged converted."""
    a = {k: _conv(answers.get(k)) for k in ("g1", "s2", "g2", "t4", "g4", "v1", "v2", "v3", "v4")}
    return {"policy": a["g1"], "accountability": a["s2"], "inventory": a["g2"], "monitoring": a["t4"],
            "incidents": a["g4"],
            "in_use": (a["v1"] or 0) >= 2.5 or (a["v2"] or 0) >= 1.25,
            "production": (a["v2"] or 0) >= 2.5,
            "scaled": (a["v3"] or 0) >= 3.75 or (a["v4"] or 0) >= 3.75,
            "_sources": {"policy": "g1 (converted 0-4)", "accountability": "s2 (converted 0-4)",
                         "inventory": "g2 risk-assessed use cases (proxy, converted 0-4)", "monitoring": "t4 (converted 0-4)",
                         "incidents": "g4 logging and audit (proxy, converted 0-4)", "in_use": "v1/v2",
                         "production": "v2", "scaled": "v3/v4"},
            "converted": True}
