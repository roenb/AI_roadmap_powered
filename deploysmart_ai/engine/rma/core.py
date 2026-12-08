"""RMA compute engine (FS-RMA-001 sections 3.2-3.12): profile card, obligations, branching, weights, targets,
weighted scoring with explanations, posture, gap register, phases, module mapping, AI inventory and flags.

compute(ctx) is a pure function: the same context always gives the same result (idempotent, FR-3.9.1).
Scale: maturity levels 0-5 (anchored). N/A answers are excluded from denominators (BR-11).
Domain scores stay within 0-5; domain weights act when aggregating the posture score and ranking gaps
(deliberate deviation from the multiplier wording in FR-3.4.3, locked in arbitration R7).
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict

from . import journey as J
from . import rules as R
from .validate import has_cycle

TIER_KEYS = {"tier1": 1, "domains": 2, "tier3": 3, "tier4": 4}
SIZE_BANDS = [(10, "micro"), (50, "small"), (250, "medium"), (1000, "large")]


def size_band(employees) -> str:
    try:
        n = int(employees)
    except (TypeError, ValueError):
        return "small"
    for lim, b in SIZE_BANDS:
        if n < lim:
            return b
    return "enterprise"


def r2(x):
    return None if x is None else round(float(x) + 1e-9, 2)


# ------------------------------------------------------------------ question index
def question_index(bank: dict) -> dict:
    """qid -> {tier, group, domain, q}"""
    idx = {}
    for sub, qs in bank["tier1"].items():
        for q in qs:
            idx[q["id"]] = {"tier": "tier1", "group": sub, "domain": None, "q": q}
    for d in bank["domains"]:
        for q in d["questions"]:
            idx[q["id"]] = {"tier": "domains", "group": d["id"], "domain": d["id"], "q": q}
    for sub, qs in bank["tier3"].items():
        for q in qs:
            idx[q["id"]] = {"tier": "tier3", "group": sub, "domain": None, "q": q}
    for sub, qs in bank["tier4"].items():
        for q in qs:
            idx[q["id"]] = {"tier": "tier4", "group": sub, "domain": "J", "q": q}
    return idx


# ------------------------------------------------------------------ overrides
def _apply_overrides(ctx: dict):
    """Returns (effective answers, override map kind->key->override). Original values are kept."""
    ov = defaultdict(dict)
    for o in ctx.get("overrides", []) or []:
        if len(str(o.get("rationale", "")).strip()) < 20:
            continue                                     # BR-03: never applied without rationale
        ov[o["kind"]][str(o["key"])] = o
    answers = {}
    for qid, a in (ctx.get("answers") or {}).items():
        a = dict(a or {})
        if str(qid) in ov.get("answer", {}):
            o = ov["answer"][str(qid)]
            a = {**a, "original": a.get("level"), "level": o["value"], "overridden": True, "override": o}
        answers[qid] = a
    return answers, ov


def _level(a):
    if not a or a.get("na"):
        return None
    v = a.get("level")
    return None if v is None else max(0.0, min(5.0, float(v)))


# ------------------------------------------------------------------ main
def compute(ctx: dict) -> dict:
    bank, rules = R.load("questions"), R.load("rules")
    idx = question_index(bank)
    profile = dict(ctx.get("profile") or {})
    answers, ov = _apply_overrides(ctx)
    levels = {qid: _level(a) for qid, a in answers.items()}
    explain: dict[str, dict] = {}
    log: list[dict] = []                                  # every rule evaluated that fired (FR-3.2.4)

    def fired(kind, rule, effect):
        log.append({"kind": kind, "rule": rule["id"], "why": rule.get("why", ""), "effect": effect})

    # ---- flags needed by rules
    flags: set[str] = set()
    t4 = ctx.get("t4") or {}
    usecases = list(ctx.get("usecases") or [])
    ai_tiers = [classify_usecase(u, t4) for u in usecases]
    if any(t["tier"] in ("high", "prohibited") for t in ai_tiers):
        flags.add("high_risk_ai")
    shadow = rules.get("shadow_ai", {})
    base_ctx = {"profile": profile, "answers": levels, "flags": flags}
    shadow_hit = R.evaluate(shadow.get("when"), base_ctx)
    if shadow_hit:
        flags.add("shadow_ai")
        fired("flag", {"id": "SHADOW-AI", "why": shadow.get("why", "")}, "shadow_ai")
    base_ctx["flags"] = flags

    # ---- scope and branching
    scope = dict(ctx.get("scope") or {})
    tiers = sorted(set(scope.get("tiers") or [0, 1, 2, 3, 4]) | {0})          # Tier 0 mandatory (FR-3.1.2)
    doms_all = {d["id"]: d for d in bank["domains"]}
    core = [d["id"] for d in bank["domains"] if d["kind"] == "core"]
    in_scope = list(scope.get("domains") or core)
    excluded, tier_modes = set(), {"tier3": "standard", "tier4": "standard"}
    for rule in sorted(rules["branching"], key=lambda r: r["priority"]):
        if not R.evaluate(rule["when"], base_ctx):
            continue
        eff = []
        for d in rule.get("include_domains", []):
            if d not in in_scope:
                in_scope.append(d); eff.append(f"+{d}")
        for d in rule.get("exclude_domains", []):
            excluded.add(d); eff.append(f"-{d}")
        if rule.get("tier4") == "optional":
            tier_modes["tier4"] = "optional"; eff.append("tier4 optional")
        if rule.get("tier3_mode"):
            tier_modes["tier3"] = rule["tier3_mode"]; eff.append(f"tier3 {rule['tier3_mode']}")
        fired("branching", rule, ", ".join(eff))
    for key, o in ov.get("branching", {}).items():           # consultant override of a branching decision
        if o["value"] == "include" and key not in in_scope:
            in_scope.append(key); excluded.discard(key)
        elif o["value"] == "exclude":
            excluded.add(key)
        log.append({"kind": "override", "rule": f"branching:{key}", "why": o["rationale"], "effect": o["value"]})
    domains = [d for d in in_scope if d in doms_all and d not in excluded]

    # ---- weights (contributions kept for explainability)
    weights = {d: {"value": 1.0, "contributions": []} for d in doms_all}
    tmpl = _template(scope.get("template"))
    for d, f in (tmpl.get("weights") or {}).items():
        if d in weights:
            weights[d]["value"] *= f; weights[d]["contributions"].append({"source": f"template {tmpl['id']}", "factor": f})
    for rule in rules["weights"]:
        if not R.evaluate(rule["when"], base_ctx):
            continue
        targets = list(rule.get("domains", []))
        if rule.get("incident_map"):
            targets = [rule["incident_map"][i] for i in profile.get("0.13", []) or [] if i in rule["incident_map"]]
        for d in targets:
            weights[d]["value"] *= rule["factor"]
            weights[d]["contributions"].append({"source": rule["id"], "factor": rule["factor"], "why": rule["why"]})
        fired("weight", rule, ", ".join(f"{d} x{rule['factor']}" for d in targets))
    for d, o in ov.get("weight", {}).items():
        if d in weights:
            weights[d]["contributions"].append({"source": "consultant override", "set_to": o["value"], "why": o["rationale"]})
            weights[d]["value"] = float(o["value"]); weights[d]["overridden"] = True
    for d in weights:
        weights[d]["value"] = r2(weights[d]["value"])

    # ---- targets
    band = size_band(profile.get("0.2"))
    tconf = rules["targets"]
    targets = {}
    for d in list(doms_all) + ["foundation", "tier3", "tier4"]:
        base = (tmpl.get("targets") or {}).get(d) or (tmpl.get("targets") or {}).get("default") \
            or tconf["base"]["by_size"].get(band, tconf["base"]["default"])
        steps = [{"source": "template" if tmpl.get("targets") else f"size band {band}", "value": base}]
        val = base
        for rule in tconf["adjust"]:
            ds = rule["domains"]
            applies = ds == "all" or (ds == "all_weighted" and weights.get(d, {}).get("value", 1) > 1) or (isinstance(ds, list) and d in ds)
            if applies and R.evaluate(rule["when"], base_ctx):
                val += rule["delta"]; steps.append({"source": rule["id"], "delta": rule["delta"], "why": rule["why"]})
        val = max(tconf["floor"], min(tconf["cap"], val))
        if d in ov.get("target", {}):
            o = ov["target"][d]; steps.append({"source": "consultant override", "set_to": o["value"], "why": o["rationale"]})
            val = max(0, min(5, float(o["value"])))
        targets[d] = {"value": val, "steps": steps, "overridden": d in ov.get("target", {})}

    # ---- scoring
    def mean_of(qids, node, label):
        num = den = 0.0; inputs = []
        for qid in qids:
            q = idx[qid]["q"]; lv = levels.get(qid)
            a = answers.get(qid) or {}
            if not _visible(q, profile, t4):
                continue
            if lv is None:
                inputs.append({"ref": qid, "value": None, "weight": q.get("weight", 1), "excluded": "n/a" if a.get("na") else "unanswered"})
                continue
            w = float(q.get("weight", 1)); num += lv * w; den += w
            inputs.append({"ref": qid, "value": lv, "weight": w, **({"converted": True} if a.get("converted") else {}),
                           **({"overridden": True, "original": a.get("original")} if a.get("overridden") else {})})
        val = r2(num / den) if den else None
        explain[node] = {"label": label, "value": val, "formula": "sum(level x weight) / sum(weight), N/A and unanswered excluded",
                         "inputs": inputs}
        return val

    foundation = {}
    for sub, qs in bank["tier1"].items():
        foundation[sub] = mean_of([q["id"] for q in qs], f"foundation:{sub}", f"Foundation - {sub}")
    fvals = [v for v in foundation.values() if v is not None]
    fw = {k: 1.0 for k in foundation}
    f_overall = r2(sum(foundation[k] * fw[k] for k in foundation if foundation[k] is not None) / sum(fw[k] for k in foundation if foundation[k] is not None)) if fvals else None
    explain["foundation"] = {"label": "Foundation maturity", "value": f_overall, "formula": "mean of sub-domain scores (equal weights, configurable)",
                             "inputs": [{"ref": f"foundation:{k}", "value": v, "weight": fw[k]} for k, v in foundation.items()]}

    dom_scores = {}
    for d in domains:
        s = mean_of([q["id"] for q in doms_all[d]["questions"]], f"domain:{d}", doms_all[d]["name"])
        if d in ov.get("domain_score", {}):
            o = ov["domain_score"][d]
            explain[f"domain:{d}"].update({"computed": s, "overridden": True, "override": {"value": o["value"], "rationale": o["rationale"], "by": o.get("by")}})
            s = r2(max(0, min(5, float(o["value"]))))
            explain[f"domain:{d}"]["value"] = s
        dom_scores[d] = s
    dw = [(dom_scores[d], weights[d]["value"]) for d in domains if dom_scores[d] is not None]
    dom_overall = r2(sum(s * w for s, w in dw) / sum(w for _, w in dw)) if dw else None
    explain["domains"] = {"label": "Domain maturity (weighted)", "value": dom_overall, "formula": "sum(domain score x domain weight) / sum(domain weight)",
                          "inputs": [{"ref": f"domain:{d}", "value": dom_scores[d], "weight": weights[d]["value"]} for d in domains]}

    indices = {}
    if 3 in tiers:
        names = {"board": "Board Governance Index", "lod": "3LoD Maturity Index", "ecosystem": "Ecosystem Resilience Index", "assurance": "Assurance Index"}
        for sub, qs in bank["tier3"].items():
            indices[sub] = {"name": names.get(sub, sub), "value": mean_of([q["id"] for q in qs], f"tier3:{sub}", names.get(sub, sub)),
                            "mode": tier_modes["tier3"] if sub == "board" else "standard"}
    t3vals = [v["value"] for v in indices.values() if v["value"] is not None]
    t3_overall = r2(sum(t3vals) / len(t3vals)) if t3vals else None
    explain["tier3"] = {"label": "3LoD / board", "value": t3_overall, "formula": "mean of indices",
                        "inputs": [{"ref": f"tier3:{k}", "value": v["value"], "weight": 1} for k, v in indices.items()]}

    ai_dims = {}
    if 4 in tiers:
        for sub, qs in bank["tier4"].items():
            ai_dims[sub] = mean_of([q["id"] for q in qs], f"tier4:{sub}", f"AI risk - {sub}")
    t4vals = [v for v in ai_dims.values() if v is not None]
    t4_overall = r2(sum(t4vals) / len(t4vals)) if t4vals else None
    explain["tier4"] = {"label": "AI risk maturity", "value": t4_overall, "formula": "mean of the AI dimensions",
                        "inputs": [{"ref": f"tier4:{k}", "value": v, "weight": 1} for k, v in ai_dims.items()]}

    comp_w = rules["posture"]["components"]
    comps = {"foundation": f_overall if 1 in tiers else None, "domains": dom_overall if 2 in tiers else None,
             "tier3": t3_overall if 3 in tiers else None, "tier4": t4_overall if 4 in tiers else None}
    used = {k: v for k, v in comps.items() if v is not None}
    posture = r2(sum(v * comp_w[k] for k, v in used.items()) / sum(comp_w[k] for k in used)) if used else None
    visible_q = [qid for qid, m in idx.items() if _in_scope(m, tiers, domains) and _visible(m["q"], profile, t4)]
    answered = [q for q in visible_q if q in answers and (answers[q].get("na") or answers[q].get("level") is not None)]
    completion = round(len(answered) / len(visible_q), 3) if visible_q else 0.0
    provisional = completion < rules["posture"]["provisional_below"]
    explain["posture"] = {"label": "Overall risk posture", "value": posture, "formula": "weighted mean of components in scope",
                          "inputs": [{"ref": k, "value": v, "weight": comp_w[k]} for k, v in comps.items()],
                          "confidence": completion, "provisional": provisional}

    # ---- gaps
    sev = rules["severity"]
    rank = rules["ranking"]
    regulated = profile.get("0.6") not in (None, "", "unregulated")
    gaps = []
    for qid in visible_q:
        m = idx[qid]; lv = levels.get(qid)
        if lv is None:
            continue
        dkey = m["domain"] or {"tier1": "foundation", "tier3": "tier3", "tier4": "tier4"}[m["tier"]]
        tgt = targets.get(m["domain"] or dkey, targets.get(dkey))["value"]
        if m["tier"] == "tier3" and m["group"] == "board" and tier_modes["tier3"] == "aspirational":
            tgt = min(tgt, 3)
        g = round(tgt - lv, 2)
        if g < 1:
            continue
        dweight = weights.get(m["domain"], {}).get("value", 1.0) if m["domain"] else 1.0
        if g >= sev["critical"]["gap_gte"] or (lv == 0 and regulated and dweight > 1):
            severity = "critical"
        elif g >= 2:
            severity = "high"
        else:
            severity = "medium"
        q = m["q"]
        kind = doms_all[m["domain"]]["kind"] if m["domain"] in doms_all else "core"
        gaps.append({"id": f"GAP-{qid}", "question": qid, "tier": m["tier"], "domain": m["domain"], "group": m["group"],
                     "control": q["text"], "current": lv, "target": tgt, "gap": g, "severity": severity,
                     "domain_weight": dweight, "impact": rank["impact_by_domain_kind"].get(kind, 1.0),
                     "maps_to": q.get("maps_to", []), "recommended_action": q.get("level5", ""),
                     "risk_if_unaddressed": _risk_text(m, doms_all), "evidence": {"answer": answers.get(qid, {}).get("level"),
                     "converted": bool(answers.get(qid, {}).get("converted")), "rationale": answers.get(qid, {}).get("rationale", "")},
                     "owner": "", "effort": None, "dependencies": [], "overridden": bool(answers.get(qid, {}).get("overridden"))})
    # ---- phases (rules by priority; first match wins; overrides last)
    pnames = rules["phase_names"]
    for g in gaps:
        gctx = {**base_ctx, "gap": g}
        for rule in sorted(rules["phases"], key=lambda r: r["priority"]):
            if R.evaluate(rule["when"], gctx):
                if rule["phase"] == "by_score":
                    s = g["gap"] * g["domain_weight"] * g["impact"]
                    ph = next(p for lim, p in rule["thresholds"] if s >= lim)
                    g["phase_rationale"] = f"{rule['id']}: weighted risk {s:.2f}"
                else:
                    ph = rule["phase"]; g["phase_rationale"] = f"{rule['id']}: {rule['why']}"
                g["phase"] = ph; g["phase_rule"] = rule["id"]
                break
        if g["id"] in ov.get("phase", {}):
            o = ov["phase"][g["id"]]
            g["phase_original"] = g["phase"]; g["phase"] = int(o["value"]); g["phase_overridden"] = True
            g["phase_rationale"] += f" | override: {o['rationale']}"
        g["phase_name"] = pnames[str(g["phase"])]
        urg = rank["urgency_by_phase"][str(g["phase"])]
        reg_w = 1.5 if (regulated and g["domain_weight"] > 1) else 1.0
        g["rank_score"] = round(reg_w * g["impact"] * g["gap"] * g["domain_weight"] * urg, 3)
        g["rank_explain"] = f"reg_weight {reg_w} x impact {g['impact']} x gap {g['gap']} x domain weight {g['domain_weight']} x urgency {urg}"
    # dependencies: foundation (policy/governance) gaps before AI/domain gaps that rely on them
    deps = ctx.get("dependencies") or []
    gid = {g["id"]: g for g in gaps}
    edges = defaultdict(list)
    for d in deps:                                        # (dependent, prerequisite); malformed pairs are reported, not fatal
        if not (isinstance(d, (list, tuple)) and len(d) == 2):
            continue
        a, b = d
        if a in gid and b in gid and b not in edges[a]:
            edges[a].append(b)
    cyc = has_cycle(dict(edges))
    dep_errors = []
    if cyc:
        dep_errors.append("dependency cycle rejected: " + " -> ".join(cyc))
        edges = defaultdict(list)
    for a, bs in edges.items():
        gid[a]["dependencies"] = bs
    changed = True
    while changed:                                        # BR-05 to a fixpoint: chains (x->y->z) are respected
        changed = False
        for a, bs in edges.items():
            for b in bs:                                  # prerequisite phase <= dependent phase
                if gid[b]["phase"] > gid[a]["phase"]:
                    gid[b]["phase_rationale"] += f" | moved to phase {gid[a]['phase']} because {a} depends on it"
                    gid[b]["phase"] = gid[a]["phase"]; gid[b]["phase_name"] = pnames[str(gid[b]["phase"])]
                    changed = True
    for g in gaps:                                        # ranking follows the final phase
        urg = rank["urgency_by_phase"][str(g["phase"])]
        reg_w = 1.5 if (regulated and g["domain_weight"] > 1) else 1.0
        g["rank_score"] = round(reg_w * g["impact"] * g["gap"] * g["domain_weight"] * urg, 3)
        g["rank_explain"] = f"reg_weight {reg_w} x impact {g['impact']} x gap {g['gap']} x domain weight {g['domain_weight']} x urgency {urg}"
    gf = ctx.get("gap_fields") or {}                      # FR-3.10.2 owner / effort set by the consultant
    eff_default = {m["id"]: m.get("effort") for m in R.load("modules")["modules"]}
    gaps.sort(key=lambda g: (-g["rank_score"], g["question"]))
    pins = [p for p in (ctx.get("pins") or []) if p in gid]
    top10 = pins + [g["id"] for g in gaps if g["id"] not in pins]
    top10 = top10[:10]

    # ---- module mapping
    mods = R.load("modules")["modules"]
    mapping = map_modules(gaps, mods, ov.get("module", {}))
    for g in gaps:
        f = gf.get(g["id"]) or {}
        g["owner"] = str(f.get("owner") or "")
        g["effort"] = f.get("effort") or next((eff_default.get(m) for m in g["modules"] if eff_default.get(m)), None)
        g["effort_source"] = "consultant" if f.get("effort") else ("module catalogue" if g["effort"] else "")
        if f.get("due"):
            g["due"] = str(f["due"])
    phase_dist = {str(p): sum(1 for g in gaps if g["phase"] == p) for p in (1, 2, 3, 4)}
    phase_modules = {str(p): sorted({m for g in gaps if g["phase"] == p for m in g["modules"]}) for p in (1, 2, 3, 4)}
    module_counts = defaultdict(int)
    for g in gaps:
        for m in g["modules"]:
            module_counts[m] += 1

    # ---- validation warnings (non-blocking, FR-3.7.4)
    warnings = []
    for v in rules.get("validation", []):
        if v.get("kind") == "rationale":
            for qid, a in answers.items():
                if a.get("level") in v["levels"] and not str(a.get("rationale", "")).strip() and qid in idx:
                    warnings.append({"id": v["id"], "question": qid, "message": v["message"]})
        elif R.evaluate(v["when"], base_ctx):
            warnings.append({"id": v["id"], "message": v["message"]})
    dismissed = {w.get("id") + ":" + str(w.get("question", "")) for w in ctx.get("dismissed_warnings", [])}
    for w in warnings:
        w["dismissed"] = (w["id"] + ":" + str(w.get("question", ""))) in dismissed

    # ---- obligations register (FR-3.2.3)
    obl = obligations_for(profile)

    result = {
        "schema": "deploysmart.rma.result/1", "config": R.versions(),
        "profile_card": profile_card(profile, ctx.get("tools") or []),
        "scope": {"tiers": tiers, "domains": domains, "excluded": sorted(excluded), "tier_modes": tier_modes,
                  "template": tmpl.get("id")},
        "branching_log": log, "obligations": obl,
        "weights": {d: weights[d] for d in domains},
        "targets": targets,
        "scores": {"foundation": {"subdomains": foundation, "overall": f_overall},
                   "domains": {d: {"name": doms_all[d]["name"], "score": dom_scores[d], "weight": weights[d]["value"],
                                   "target": targets[d]["value"]} for d in domains},
                   "domains_overall": dom_overall, "tier3": {"indices": indices, "overall": t3_overall},
                   "tier4": {"dimensions": ai_dims, "overall": t4_overall},
                   "posture": {"score": posture, "components": comps, "weights": comp_w, "confidence": completion,
                               "provisional": provisional}},
        "gaps": gaps, "top10": top10, "phase_distribution": phase_dist, "phase_modules": phase_modules,
        "module_gap_counts": dict(module_counts), "unmapped_gaps": [g["id"] for g in gaps if not g["modules"]],
        "dependency_errors": dep_errors,
        "ai": {"usecases": [{**u, **t} for u, t in zip(usecases, ai_tiers)], "flags": sorted(flags),
               "shadow_ai": shadow_flag(profile, shadow, shadow_hit),
               "agentic_checklist": agentic_checklist(usecases, t4, levels, targets)},
        "journey": J.assess(profile.get("0.20"), J.signals_from_rma(profile, levels), profile.get("0.21")),
        "warnings": warnings, "explain": explain, "completion": completion,
        "overrides": [{"kind": k, "key": key, **{x: o.get(x) for x in ("value", "rationale", "by", "at")}} for k, d in ov.items() for key, o in d.items()],
    }
    result["fingerprint"] = hashlib.sha256(json.dumps({k: v for k, v in result.items() if k != "explain"}, sort_keys=True, default=str).encode()).hexdigest()[:16]
    return result


# ------------------------------------------------------------------ helpers
def _template(tid):
    for t in R.load("templates")["templates"]:
        if t["id"] == tid:
            return t
    return {}


def _visible(q, profile, t4) -> bool:
    c = q.get("condition")
    if not c:
        return True
    v = (t4 or {}).get(c["field"]) or profile.get(c["field"]) or []
    return c["includes"] in (v if isinstance(v, list) else [v])


def _in_scope(m, tiers, domains) -> bool:
    if m["tier"] == "domains":
        return 2 in tiers and m["domain"] in domains
    return TIER_KEYS[m["tier"]] in tiers


def _risk_text(m, doms_all) -> str:
    if m["domain"] in doms_all:
        return f"Weakness in {doms_all[m['domain']]['name'].lower()} can lead to incidents, losses or regulatory findings."
    return {"tier1": "Weak foundations make every other control unreliable.",
            "tier3": "Without independent oversight, risks are not challenged or escalated.",
            "tier4": "AI-specific harms (data leakage, wrong decisions, non-compliance) go undetected."}.get(m["tier"], "")


def map_modules(gaps, mods, overrides) -> dict:
    """Gap type + domain -> modules ranked by fit (question match 2, domain match 1). Unmapped -> bespoke."""
    out = {}
    for g in gaps:
        scored = []
        for m in mods:
            fit = 0
            if g["question"] in m.get("addresses", {}).get("questions", []):
                fit += 2
            if g["domain"] and g["domain"] in m.get("addresses", {}).get("domains", []):
                fit += 1
            if fit and (not m.get("phases") or g["phase"] in m["phases"] or fit >= 2):
                scored.append((fit, m["id"]))
        scored.sort(key=lambda x: (-x[0], x[1]))
        ids = [i for _, i in scored[:3]]
        if g["id"] in overrides:
            ids = list(overrides[g["id"]]["value"]); g["modules_overridden"] = True
        g["modules"] = ids
        g["mapping"] = "bespoke/custom" if not ids else "catalogue"
        out[g["id"]] = ids
    return out


def obligations_for(profile) -> list:
    sel = set(profile.get("0.7") or [])
    jur = set(profile.get("0.5") or [])
    data = set(profile.get("0.8") or [])
    if data & {"PII", "special_category", "PHI", "children"}:
        if "EU" in jur:
            sel.add("GDPR")
        if "UK" in jur:
            sel.add("UK_GDPR")
    if (profile.get("0.14") not in (None, "", "none")) and "EU" in jur:
        sel.add("EU_AI_ACT")
    items = [o for o in R.load("obligations")["items"] if o["source"] in sel]
    return [{**o, "why": "selected" if o["source"] in set(profile.get("0.7") or []) else "derived from jurisdiction, data or AI use"} for o in items]


def profile_card(profile, tools) -> dict:
    keys = {"0.1": "structure", "0.2": "employees", "0.3": "revenue", "0.4": "sector", "0.5": "jurisdictions", "0.6": "regulatory_status",
            "0.8": "data_sensitivity", "0.14": "ai_use", "0.13": "incidents", "0.12": "tooling", "0.15": "risk_headcount", "0.16": "board",
            "0.17": "ambition_24m", "0.20": "ai_journey_self", "0.21": "solution_known"}
    card = {v: profile.get(k) for k, v in keys.items()}
    card["size_band"] = size_band(profile.get("0.2"))
    card["tools"] = list(tools)
    return card


# ------------------------------------------------------------------ AI (FR-3.6.3 - 3.6.7)
PROHIBITED = {"social_scoring", "manipulation", "untargeted_face_scraping", "emotion_recognition_work", "predictive_policing_individual"}
HIGH = {"recruitment", "credit_scoring", "insurance_pricing", "education_assessment", "biometric_identification", "critical_infrastructure",
        "essential_services_access", "law_enforcement", "migration", "justice", "safety_component"}
LIMITED = {"chatbot", "content_generation", "deepfake", "emotion_recognition"}


def classify_usecase(u: dict, t4: dict) -> dict:
    purpose = u.get("purpose_class") or ""
    data = set(u.get("data") or [])
    if purpose in PROHIBITED:
        tier, why = "prohibited", "EU AI Act art. 5 practice"
    elif purpose in HIGH or "biometric" in (u.get("type") or []):
        tier, why = "high", "EU AI Act Annex III area"
    elif purpose in LIMITED or "customers" in (u.get("users") or []) or "public" in (u.get("users") or []):
        tier, why = "limited", "transparency obligations (art. 50)"
    else:
        tier, why = "minimal", "no specific obligations beyond AI literacy"
    if tier in ("minimal", "limited") and data & {"special_category", "PHI", "children"}:
        why += "; sensitive data - DPIA recommended"
    if u.get("tier_override"):
        o = u["tier_override"]
        if len(str(o.get("rationale", ""))) >= 20:
            return {"tier": o["value"], "tier_rationale": f"{why} | override: {o['rationale']}", "tier_overridden": True}
    return {"tier": tier, "tier_rationale": why}


def shadow_flag(profile, conf, hit) -> dict | None:
    if not hit:
        return None
    data = set(profile.get("0.8") or [])
    order = ["critical", "high", "medium"]
    sev = "medium"
    for d, s in (conf.get("severity_by_data") or {}).items():
        if d in data and order.index(s) < order.index(sev):
            sev = s
    return {"severity": sev, "phase": 1, "why": conf.get("why", ""),
            "advice": "Run an AI-use discovery (survey + network/browser telemetry), publish an acceptable-use rule within 30 days, "
                      "and route staff to an approved, logged AI assistant with PII masking."}


def agentic_checklist(usecases, t4, levels, targets) -> list:
    if "agentic" not in (t4.get("4.2") or []):
        return []
    items = [("autonomy_limits", "Autonomy limits defined and enforced", "4.24"), ("tool_permissions", "Tool permissions scoped (least privilege)", "4.16"),
             ("identity", "Agent acts under its own identity", "4.25"), ("action_logging", "Every action logged and reviewable", "4.24"),
             ("kill_switch", "Kill-switch tested", "4.24"), ("human_in_loop", "Human in the loop for material actions", "4.18")]
    agentic = [u for u in usecases if "agentic" in (u.get("type") or [])] or [{"name": "agentic AI (all)"}]
    out = []
    tgt = targets.get("tier4", {}).get("value", 3)
    for u in agentic:
        for key, label, qid in items:
            cur = levels.get(qid)
            gap = None if cur is None else round(max(0, tgt - cur), 2)
            out.append({"usecase": u.get("name"), "item": key, "label": label, "question": qid, "current": cur, "target": tgt,
                        "gap": gap, "phase": 1 if (gap or 0) >= 2 else 2})
    return out
