"""IAIso 5 analysis: maps a finished assessment onto the IAIso Framework v5.0 containment layers and
core invariants (data in iaiso5.json). Deterministic and offline: no model is involved, so the same
answers always give the same analysis. Works for the readiness check and every suite assessment.

analyse(kind, profile, answers, followups) -> dict stored as result["iaiso5"] (language neutral).
localise(lang, data) -> the same with titles, status labels and question texts in `lang`.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

VERSION = "1"
IN_PLACE, PARTIAL = 75.0, 40.0


@lru_cache(maxsize=1)
def spec() -> dict:
    return json.loads((Path(__file__).with_name("iaiso5.json")).read_text(encoding="utf-8"))


def _status(score):
    if score is None:
        return "not_covered"
    return "in_place" if score >= IN_PLACE else "partial" if score >= PARTIAL else "gap"


def _questions(kind: str, profile: dict, answers: dict, followups: dict):
    """-> (role, {qid: (answer 0-4, maps_to set, english text, band)}) for every question the person was
    shown. Unanswered visible questions count as 0, as in the scoring engines; 'not applicable' (-1) is left out."""
    from engine import scoring
    from engine import suite
    if kind in suite.ASSESSMENT_IDS:
        clean = suite.sanitize(kind, profile.get("suite") or {}, answers, followups or {})
        p, ans = clean["profile"], clean["answers"]
        pl = suite.plan(kind, p, ans, clean["followups"])
        d = suite.assessment(kind)
        out = {}
        for x in pl["dimensions"]:
            for qv in x["questions"]:
                q = d["_q"][qv["id"]][1]
                v = ans.get(q["id"])
                if v == -1:
                    continue
                out[q["id"]] = (int(v or 0), set(q.get("maps_to", [])), q["text"], p.get("size_band"))
        return p.get("ai_role", "deployer"), out
    out = {}
    for qid, (_, q) in scoring.Q_BY_ID.items():
        v = scoring._clamp(answers.get(qid))
        out[qid] = (int(v or 0), set(), q["text"], None)
    return None, out


def _applies(rule: dict | None, role, qs: dict) -> bool:
    if not rule:
        return True
    if role is not None:                                   # suite: the profile says who builds models
        return role in rule.get("role_in", [])
    return all(qs.get(k, (0,))[0] >= n for k, n in rule.get("readiness_answer_min", {}).items())


def _unit(u: dict, role, qs: dict, readiness: bool) -> dict:
    if not _applies(u.get("applies_if"), role, qs):
        return {"id": u["id"], "status": "not_applicable", "score": None, "questions": [], "n": 0, "weakest": None}
    want = set(u["readiness"]) if readiness else set(u["controls"])
    hit = sorted(q for q, (_, maps, _, _) in qs.items() if (q in want if readiness else maps & want))
    if not hit:
        return {"id": u["id"], "status": "not_covered", "score": None, "questions": [], "n": 0, "weakest": None}
    score = round(sum(qs[q][0] for q in hit) / (4 * len(hit)) * 100, 1)
    low = min(hit, key=lambda q: (qs[q][0], q))
    weakest = None if qs[low][0] >= 4 else {"id": low, "answer": qs[low][0], "text": qs[low][2], "band": qs[low][3]}
    return {"id": u["id"], "status": _status(score), "score": score, "questions": hit, "n": len(hit), "weakest": weakest}


def analyse(kind: str, profile: dict | None, answers: dict | None, followups: dict | None = None) -> dict:
    sp = spec()
    profile, answers = profile or {}, answers or {}
    role, qs = _questions(kind, profile, answers, followups or {})
    readiness = role is None
    layers = [_unit(u, role, qs, readiness) for u in sp["layers"]]
    invariants = [_unit(u, role, qs, readiness) for u in sp["invariants"]]
    scored = [x["score"] for x in layers if x["score"] is not None]
    overall = round(sum(scored) / len(scored), 1) if scored else None
    return {"framework": sp["framework"], "version": VERSION, "assessment": kind, "overall": overall,
            "overall_status": _status(overall), "covered": len(scored),
            "applicable": sum(x["status"] != "not_applicable" for x in layers),
            "layers": layers, "invariants": invariants,
            "gaps": [x["id"] for x in layers + invariants if x["status"] == "gap"]}


def labels(lang: str) -> dict:
    i = spec()["i18n"]
    return i.get(lang) or i["en"]


def _q_text(lang: str, kind: str, w: dict) -> str:
    try:
        if kind == "readiness" or not kind:
            from engine import i18n
            return i18n.bundle(lang)["content"]["q"].get(w["id"], {}).get("text") or w["text"]
        from engine.suite import l10n
        return l10n.q_text(lang, w["id"], w.get("band"), w["text"])
    except Exception:  # noqa: BLE001 - a missing translation falls back to English, never fails the report
        return w["text"]


def localise(lang: str, data: dict | None) -> dict | None:
    if not data:
        return None
    lb = labels(lang)
    en = labels("en")
    kind = data.get("assessment") or "readiness"

    def one(x, group):
        name, desc = lb[group].get(x["id"]) or en[group][x["id"]]
        w = x.get("weakest")
        note = lb["not_covered_note"] if x["status"] == "not_covered" else lb["na_note"] if x["status"] == "not_applicable" else ""
        return {**x, "name": name, "desc": desc, "status_label": lb["st"][x["status"]], "note": note,
                "weakest_text": _q_text(lang, kind, w) if w else ""}

    return {**data, "labels": {k: v for k, v in lb.items() if isinstance(v, str)},
            "overall_label": lb["st"][data["overall_status"]],
            "layers": [one(x, "layers") for x in data["layers"]],
            "invariants": [one(x, "inv") for x in data["invariants"]]}


def validate() -> list[str]:
    """Spec checks: every mapped control exists in the ontology, every readiness id exists, all languages complete."""
    from engine import scoring
    from engine import suite
    errs = []
    sp = spec()
    known = set()
    for a in suite.ASSESSMENT_IDS:
        for _, q in suite.assessment(a)["_q"].values():
            known |= set(q.get("maps_to", []))
    for u in sp["layers"] + sp["invariants"]:
        if not u.get("why"):
            errs.append(f"{u['id']}: no rationale ('why')")
        errs += [f"{u['id']}: unknown control {c}" for c in u["controls"] if c not in known]
        errs += [f"{u['id']}: unknown readiness question {q}" for q in u["readiness"] if q not in scoring.Q_BY_ID]
    en = sp["i18n"]["en"]
    for lang, b in sp["i18n"].items():
        for k, v in en.items():
            if k not in b:
                errs.append(f"{lang}: missing {k}")
            elif isinstance(v, dict) and set(v) - set(b[k]):
                errs.append(f"{lang}: {k} missing {sorted(set(v) - set(b[k]))}")
    return errs
