"""Assessment suite: data-driven forms (security, sovereignty, governance, innovation) on one shared engine.

Everything here is deterministic. The server owns the plan (which questions, which wording, which chips,
which follow-ups); the browser and the optional small-model ranker can only re-order chips the plan
already allows. `sanitize` re-computes the plan at submit time, so hidden or forged answers and chip ids
that are not in the catalogue are dropped before scoring.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
BANDS = ["micro", "small", "medium", "large", "enterprise"]
BAND_RANGES = {"micro": (1, 9), "small": (10, 49), "medium": (50, 249), "large": (250, 999), "enterprise": (1000, None)}
COST = ["free", "low", "mid", "high", "enterprise"]
ROLES = ["none", "deployer", "provider", "both"]
REGIONS = ["EU", "UK", "CH", "US", "APAC", "MEA", "LATAM", "Other"]
RESIDENCY = ["cloud_ok", "eu_only", "local_only"]
INDUSTRIES = ["Financial services", "Healthcare & life sciences", "Manufacturing", "Retail & e-commerce",
              "Professional services", "Technology & software", "Public sector", "Energy & utilities",
              "Logistics & transport", "Other"]
REGULATED = {"Financial services", "Healthcare & life sciences", "Public sector", "Energy & utilities"}
NIS2_SECTORS = {"Financial services", "Healthcare & life sciences", "Public sector", "Energy & utilities",
                "Logistics & transport", "Technology & software", "Manufacturing"}
# AI use cases the person can pick on the profile step. `high` marks areas listed in AI Act Annex III
# (or safety components under Annex I); `personal` marks uses that process personal data by nature.
AI_USES = {
    "productivity": {"label": "Writing, summarising, internal productivity"},
    "coding": {"label": "Software development"},
    "analytics": {"label": "Analytics and forecasting"},
    "content": {"label": "Marketing and generated content", "personal": True},
    "chatbot": {"label": "Customer-facing chatbot or assistant", "personal": True},
    "hr": {"label": "Recruitment, HR or worker management", "high": True, "personal": True},
    "credit": {"label": "Credit scoring or insurance pricing", "high": True, "personal": True},
    "education": {"label": "Education, exams or admissions", "high": True, "personal": True},
    "biometrics": {"label": "Biometrics or emotion recognition", "high": True, "personal": True},
    "essential": {"label": "Access to essential public or private services", "high": True, "personal": True},
    "safety": {"label": "Safety component of a product or critical infrastructure", "high": True},
}
EU = {"DE", "FR", "BE", "NL", "SK", "AT", "IT", "ES", "PL", "CZ", "SE", "FI", "DK", "IE", "PT", "LU", "EE"}
EUROPE_NON_EU = {"CH", "GB", "NO"}
MAX_CUSTOM = 10
MAX_CUSTOM_LEN = 60
ASSESSMENT_IDS = ["risk", "security", "sovereignty", "governance", "innovation"]


class SuiteError(ValueError):
    pass


# --------------------------------------------------------------------------------------------- loading
@lru_cache(maxsize=1)
def ontology() -> dict:
    return json.loads((HERE / "ontology.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def catalog() -> dict:
    c = json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))
    c["by_id"] = {t["id"]: t for t in c["tools"]}
    return c


@lru_cache(maxsize=8)
def assessment(aid: str) -> dict:
    if aid not in ASSESSMENT_IDS:
        raise SuiteError(f"unknown assessment {aid!r}")
    d = json.loads((HERE / "assessments" / f"{aid}.json").read_text(encoding="utf-8"))
    d["_q"] = {q["id"]: (dim, q) for dim in d["dimensions"] for q in dim["questions"]}
    d["_fu"] = {f["id"]: f for f in d.get("followups", [])}
    return d


def listing() -> list[dict]:
    out = []
    for aid in ASSESSMENT_IDS:
        d = assessment(aid)
        out.append({k: d[k] for k in ("id", "title", "subtitle", "story", "icon", "color", "minutes", "standards")}
                   | {"questions": len(d["_q"]), "dimensions": [x["name"] for x in d["dimensions"]], "light": bool(d.get("light"))})
    return out


# --------------------------------------------------------------------------------------------- validation
OPS = {"size_in", "industry_in", "role_in", "region_in", "residency_in", "signal", "answer", "followup", "tool",
       "all", "any", "not"}
SIGNALS = {"uses_genai", "uses_ai_platform", "self_hosted_ai", "us_cloud_act", "eu_cloud", "regulated",
           "nis2_sector", "high_risk_use", "personal_data_ai", "has_siem", "has_edr", "has_dlp", "has_sso"}


def _check_cond(c, d: dict, where: str, errs: list) -> None:
    if not isinstance(c, dict) or len(c) != 1:
        errs.append(f"{where}: condition must be an object with one operator: {c!r}")
        return
    (op, v), = c.items()
    if op not in OPS:
        errs.append(f"{where}: unknown operator {op}")
    elif op in ("all", "any"):
        if not isinstance(v, list) or not v:
            errs.append(f"{where}: {op} needs a non-empty list")
        for x in v or []:
            _check_cond(x, d, where, errs)
    elif op == "not":
        _check_cond(v, d, where, errs)
    elif op == "size_in":
        if not set(v) <= set(BANDS):
            errs.append(f"{where}: bad size band in {v}")
    elif op == "industry_in":
        if not set(v) <= set(INDUSTRIES):
            errs.append(f"{where}: bad industry in {v}")
    elif op == "role_in":
        if not set(v) <= set(ROLES):
            errs.append(f"{where}: bad role in {v}")
    elif op == "region_in":
        if not set(v) <= set(REGIONS):
            errs.append(f"{where}: bad region in {v}")
    elif op == "residency_in":
        if not set(v) <= set(RESIDENCY):
            errs.append(f"{where}: bad residency in {v}")
    elif op == "signal":
        if v not in SIGNALS:
            errs.append(f"{where}: unknown signal {v}")
    elif op == "answer":
        if v.get("q") not in d["_q"] or not ({"gte", "lte", "eq"} & set(v)):
            errs.append(f"{where}: answer condition must name a question of this assessment and gte/lte/eq")
    elif op == "followup":
        if v.get("id") not in d["_fu"] or not isinstance(v.get("in"), list):
            errs.append(f"{where}: followup condition must name a follow-up of this assessment and 'in'")
    elif op == "tool":
        if v not in catalog()["by_id"]:
            errs.append(f"{where}: unknown tool {v}")


def validate() -> list[str]:
    """Integrity of ontology, catalogue and every assessment. Empty list = valid (gate G1)."""
    errs: list[str] = []
    o = ontology()
    if o.get("schema") != "deploysmart.ontology/1":
        errs.append("ontology: wrong schema")
    for cid, c in o["controls"].items():
        if c.get("standard") not in o["standards"]:
            errs.append(f"ontology: control {cid} names unknown standard {c.get('standard')}")
    cat = catalog()
    for t in cat["tools"]:
        for k in ("min_band", "max_band"):
            if t[k] not in BANDS:
                errs.append(f"catalog: {t['id']} bad {k}")
        if BANDS.index(t["min_band"]) > BANDS.index(t["max_band"]):
            errs.append(f"catalog: {t['id']} min_band above max_band")
        if t["cost_tier"] not in COST:
            errs.append(f"catalog: {t['id']} bad cost tier")
        if t["group"] not in cat["groups"]:
            errs.append(f"catalog: {t['id']} unknown group")
    alias_owner: dict = {}
    for t in cat["tools"]:
        for a in [t["name"], *t["aliases"]]:
            k = _norm(a)
            if k in alias_owner and alias_owner[k] != t["id"]:
                errs.append(f"catalog: alias {a!r} used by {alias_owner[k]} and {t['id']}")
            alias_owner[k] = t["id"]
    seen_q: set = set()
    for aid in ASSESSMENT_IDS:
        d = assessment(aid)
        if d.get("schema") != "deploysmart.assessment/1":
            errs.append(f"{aid}: wrong schema")
        n = len(d["_q"])
        if not 15 <= n <= 18:
            errs.append(f"{aid}: {n} questions (decision: 15-18)")
        if len(d["levels"]) != 5 or [lv[0] for lv in d["levels"]] != [0, 20, 40, 60, 80]:
            errs.append(f"{aid}: levels must be 5 with floors 0/20/40/60/80")
        for s in d["standards"]:
            if s not in o["standards"]:
                errs.append(f"{aid}: unknown standard {s}")
        mapped = {o["controls"][c]["standard"] for q in d["_q"].values() for c in q[1].get("maps_to", []) if c in o["controls"]}
        if set(d["standards"]) != mapped:   # traceability: what the report lists is exactly what the questions evidence
            errs.append(f"{aid}: declared standards {sorted(set(d['standards']) - mapped)} not mapped, "
                        f"mapped standards {sorted(mapped - set(d['standards']))} not declared")
        for g in d["tool_groups"]:
            if g not in cat["groups"]:
                errs.append(f"{aid}: unknown tool group {g}")
        for dim in d["dimensions"]:
            if not dim.get("kpi"):
                errs.append(f"{aid}/{dim['id']}: missing kpi")
            for q in dim["questions"]:
                w = f"{aid}/{q['id']}"
                if q["id"] in seen_q:
                    errs.append(f"{w}: duplicate question id across suite")
                seen_q.add(q["id"])
                if not q.get("maps_to"):
                    errs.append(f"{w}: must map to at least one control")
                for c in q.get("maps_to", []):
                    if c not in o["controls"]:
                        errs.append(f"{w}: unknown control {c}")
                r = q.get("rec", {})
                if not (r.get("title") and r.get("action") and r.get("effort") in (1, 2, 3)
                        and r.get("impact") in (1, 2, 3) and r.get("phase") in (1, 2, 3, 4)):
                    errs.append(f"{w}: incomplete recommendation")
                for k in ("show_if", "na_if"):
                    if k in q:
                        _check_cond(q[k], d, f"{w}.{k}", errs)
                if set(q.get("variants", {})) - set(BANDS):
                    errs.append(f"{w}: variants keyed by unknown band")
        for r in d.get("risks", []):
            _check_cond(r["when"], d, f"{aid}/risk:{r['id']}", errs)
            if r["severity"] not in ("high", "medium"):
                errs.append(f"{aid}/risk:{r['id']}: bad severity")
        for f in d.get("followups", []):
            if "show_if" in f:
                _check_cond(f["show_if"], d, f"{aid}/fu:{f['id']}", errs)
            if not f.get("options"):
                errs.append(f"{aid}/fu:{f['id']}: needs options")
    from .l10n import validate_content
    errs += validate_content()
    return errs


# --------------------------------------------------------------------------------------------- profile
def band_for(employees) -> str:
    try:
        n = int(employees)
    except (TypeError, ValueError):
        return ""
    if n < 1:
        return ""
    for b, (lo, hi) in BAND_RANGES.items():
        if n >= lo and (hi is None or n <= hi):
            return b
    return "enterprise"


def _clean(s, n=MAX_CUSTOM_LEN) -> str:
    s = unicodedata.normalize("NFKC", str(s))
    s = "".join(ch for ch in s if unicodedata.category(ch)[0] != "C")
    return re.sub(r"\s+", " ", s).strip()[:n]


def normalize_profile(p: dict | None) -> dict:
    """Coerce a submitted profile to known values. Unknowns fall back to safe defaults."""
    p = dict(p or {})
    band = p.get("size_band") if p.get("size_band") in BANDS else band_for(p.get("employees")) or "small"
    out = {
        "size_band": band,
        "industry": p.get("industry") if p.get("industry") in INDUSTRIES else "Other",
        "region": p.get("region") if p.get("region") in REGIONS else "EU",
        "ai_role": p.get("ai_role") if p.get("ai_role") in ROLES else "deployer",
        "residency": p.get("residency") if p.get("residency") in RESIDENCY else "cloud_ok",
        "ai_uses": sorted({u for u in (p.get("ai_uses") or []) if u in AI_USES}),
        "tools": sorted({t for t in (p.get("tools") or []) if t in catalog()["by_id"]}),
        "custom_tools": [],
    }
    seen = set()
    for c in (p.get("custom_tools") or [])[:MAX_CUSTOM]:
        c = _clean(c)
        if c and c.lower() not in seen:
            seen.add(c.lower())
            out["custom_tools"].append(c)
    return out


def jurisdiction(hq: str) -> str:
    if hq == "SELF":
        return "self"
    if hq in EU:
        return "eu"
    if hq in EUROPE_NON_EU:
        return "europe"
    if hq == "US":
        return "us"
    return "other"


def signals(profile: dict) -> dict:
    cat = catalog()["by_id"]
    tools = [cat[t] for t in profile.get("tools", []) if t in cat]
    tags = {tg for t in tools for tg in t["tags"]}
    uses = profile.get("ai_uses", [])
    high = any(AI_USES[u].get("high") for u in uses)
    return {
        "uses_genai": "llm" in tags or bool(uses),
        "uses_ai_platform": any(t["group"] == "ai_platforms" for t in tools),
        "self_hosted_ai": any(t["self_hostable"] and "llm" in t["tags"] for t in tools),
        "us_cloud_act": any(t["cloud_act"] for t in tools),
        "eu_cloud": "eu_cloud" in tags or any(jurisdiction(t["hq"]) == "eu" and t["group"] == "cloud" for t in tools),
        "regulated": profile.get("industry") in REGULATED,
        "nis2_sector": profile.get("industry") in NIS2_SECTORS and profile.get("size_band") not in ("micro", "small"),
        "high_risk_use": high,
        "personal_data_ai": high or any(AI_USES[u].get("personal") for u in uses),
        "has_siem": "siem" in tags, "has_edr": "edr" in tags, "has_dlp": "dlp" in tags, "has_sso": "sso" in tags,
    }


# --------------------------------------------------------------------------------------------- conditions
def holds(c: dict | None, ctx: dict) -> bool:
    if c is None:
        return True
    (op, v), = c.items()
    p = ctx["profile"]
    if op == "all":
        return all(holds(x, ctx) for x in v)
    if op == "any":
        return any(holds(x, ctx) for x in v)
    if op == "not":
        return not holds(v, ctx)
    if op == "size_in":
        return p["size_band"] in v
    if op == "industry_in":
        return p["industry"] in v
    if op == "role_in":
        return p["ai_role"] in v
    if op == "region_in":
        return p["region"] in v
    if op == "residency_in":
        return p["residency"] in v
    if op == "signal":
        return bool(ctx["signals"].get(v))
    if op == "tool":
        return v in p["tools"]
    if op == "answer":
        a = ctx["answers"].get(v["q"])
        if a is None or a < 0:
            return False
        return ((("gte" not in v) or a >= v["gte"]) and (("lte" not in v) or a <= v["lte"])
                and (("eq" not in v) or a == v["eq"]))
    if op == "followup":
        a = ctx["followups"].get(v["id"])
        vals = a if isinstance(a, list) else [a]
        return any(x in v["in"] for x in vals if x is not None)
    raise SuiteError(f"unknown operator {op}")


# --------------------------------------------------------------------------------------------- chips
def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).casefold()
    return re.sub(r"[^0-9a-zÀ-￿]+", " ", s).strip()


def size_fit(tool: dict, band: str) -> str:
    i = BANDS.index(band)
    if i < BANDS.index(tool["min_band"]):
        return "above_size"
    if i > BANDS.index(tool["max_band"]):
        return "below_size"
    return "ok"


def cost_fit(tool: dict, band: str) -> bool:
    cap = catalog()["max_cost_by_band"][band]
    return COST.index(tool["cost_tier"]) <= COST.index(cap)


def prior(tool: dict, profile: dict) -> float:
    """Deterministic popularity prior used for chip order. Residency preferences lift EU/self-hosted tools."""
    s = float(tool["popularity"])
    j = jurisdiction(tool["hq"])
    if profile.get("residency") == "local_only" and (tool["self_hostable"] or j == "self"):
        s += 0.35
    if profile.get("residency") in ("eu_only", "local_only") and j in ("eu", "self"):
        s += 0.2
    if "industries" in tool and profile.get("industry") in tool["industries"]:
        s += 0.2
    return round(s, 4)


def chip_view(tool: dict, profile: dict) -> dict:
    return {"id": tool["id"], "name": tool["name"], "category": tool["category"],
            "jurisdiction": jurisdiction(tool["hq"]), "cloud_act": tool["cloud_act"],
            "open_source": tool["open_source"], "self_hostable": tool["self_hostable"],
            "cost_tier": tool["cost_tier"], "prior": prior(tool, profile)}


def chips(group: str, profile: dict) -> list[dict]:
    """Chips for one group: only tools whose size range includes the company and whose cost tier fits the band.
    A 5-person company is never offered SAP S/4HANA; it can still type it (see `match`)."""
    cat = catalog()
    if group not in cat["groups"]:
        raise SuiteError(f"unknown group {group!r}")
    band = profile["size_band"]
    pool = [t for t in cat["tools"] if t["group"] == group and size_fit(t, band) == "ok" and cost_fit(t, band)]
    pool.sort(key=lambda t: (-prior(t, profile), t["name"]))
    return [chip_view(t, profile) for t in pool]


def match(text: str, profile: dict) -> dict:
    """Map typed text to catalogue tools by alias. Never invents ids; unknown text stays a custom entry."""
    q = _norm(_clean(text, 80))
    if not q:
        return {"query": "", "matches": [], "custom": None}
    hits = []
    for t in catalog()["tools"]:
        names = [_norm(t["name"]), *(_norm(a) for a in t["aliases"])]
        if q in names:
            rank = 0
        elif any(n.startswith(q) for n in names) and len(q) >= 2:
            rank = 1
        elif len(q) >= 3 and any(f" {q}" in f" {n}" for n in names):
            rank = 2
        else:
            continue
        hits.append((rank, -prior(t, profile), t["name"], t))
    hits.sort(key=lambda h: h[:3])
    band = profile["size_band"]
    out = [chip_view(t, profile) | {"fit": size_fit(t, band), "cost_ok": cost_fit(t, band)} for *_, t in hits[:6]]
    return {"query": q, "matches": out, "custom": None if out and hits[0][0] == 0 else _clean(text)}


# --------------------------------------------------------------------------------------------- plan
def _ctx(profile: dict, answers: dict, followups: dict) -> dict:
    return {"profile": profile, "signals": signals(profile), "answers": answers, "followups": followups}


def _clean_answers(d: dict, answers: dict | None) -> dict:
    out = {}
    for k, v in (answers or {}).items():
        if k in d["_q"]:
            try:
                iv = int(v)
            except (TypeError, ValueError):
                continue
            if -1 <= iv <= 4:
                out[k] = iv
    return out


def plan(aid: str, profile: dict | None, answers: dict | None = None, followups: dict | None = None) -> dict:
    """The authoritative form for this person right now. Pure function of its inputs."""
    d = assessment(aid)
    p = normalize_profile(profile)
    ans = _clean_answers(d, answers)
    fus = {k: v for k, v in (followups or {}).items() if k in d["_fu"]}
    ctx = _ctx(p, ans, fus)
    band = p["size_band"]
    dims, hidden = [], []
    for dim in d["dimensions"]:
        qs = []
        for q in dim["questions"]:
            if not holds(q.get("show_if"), ctx):
                hidden.append({"id": q["id"], "text": q.get("variants", {}).get(band, q["text"]), "reason": _reason(q.get("show_if"), ctx)})
                continue
            qs.append({"id": q["id"], "text": q.get("variants", {}).get(band, q["text"]),
                       "variant": band if band in q.get("variants", {}) else None,
                       "help": q.get("help"), "na_allowed": holds(q["na_if"], ctx) if "na_if" in q else False,
                       "maps_to": q["maps_to"]})
        if qs:
            dims.append({"id": dim["id"], "name": dim["name"], "color": dim["color"], "story": dim["story"],
                         "questions": qs})
    visible = [q["id"] for x in dims for q in x["questions"]]
    answered = [k for k in visible if k in ans]
    groups = [{"id": g, "label": catalog()["groups"][g], "chips": chips(g, p)} for g in d["tool_groups"]]
    fu = _pick_followups(d, ctx, dims)
    body = {"assessment": aid, "version": d["version"], "profile": p, "signals": ctx["signals"], "dimensions": dims,
            "hidden": hidden, "tool_groups": groups, "followups": fu,
            "progress": {"visible": len(visible), "answered": len(answered)}}
    if d.get("light"):
        body["light"] = True        # risk1: short profile, no tools step
    body["plan_hash"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:16]
    return body


REASONS = {
    "size": "not relevant at your company size",
    "builds": "applies only if you build or host AI yourselves",
    "us": "applies only if you use providers headquartered outside the EU",
    "people": "applies only to AI uses involving people or high-risk areas",
    "regulated": "applies only to regulated or NIS2 sectors",
    "residency": "not relevant to your data-residency choice",
    "genai": "applies only if you use generative AI",
    "profile": "not relevant to your profile",
}


def _reason(c, ctx) -> str:
    """Reason code for a skipped question (localised in the UI and report)."""
    s = json.dumps(c or {})
    for key, needles in (("size", ("size_in",)), ("builds", ("role_in", "uses_ai_platform", "self_hosted_ai")),
                         ("us", ("us_cloud_act",)), ("people", ("high_risk_use", "personal_data_ai")),
                         ("regulated", ("regulated", "nis2_sector")), ("residency", ("residency_in",)),
                         ("genai", ("uses_genai",))):
        if any(n in s for n in needles):
            return key
    return "profile"


def _pick_followups(d: dict, ctx: dict, dims: list) -> list[dict]:
    """At most 3 follow-ups from the fixed bank: answered ones first, then weakest answered dimensions, then bank order."""
    ans = ctx["answers"]
    dscore = {}
    for x in dims:
        vals = [ans[q["id"]] for q in x["questions"] if ans.get(q["id"], -1) >= 0]
        dscore[x["id"]] = sum(vals) / len(vals) if vals else 2.0
    elig = [(i, f) for i, f in enumerate(d.get("followups", [])) if holds(f.get("show_if"), ctx)]
    fus = ctx["followups"]
    # answered follow-ups stay selected (never vanish under the person), then weakest dimensions, then bank order
    elig.sort(key=lambda e: (e[1]["id"] not in fus, min((dscore.get(t, 2.0) for t in e[1].get("tags", [])), default=2.0), e[0]))
    return [{"id": f["id"], "text": f["text"], "options": f["options"], "multi": bool(f.get("multi"))}
            for _, f in elig[:3]]


# --------------------------------------------------------------------------------------------- submit
def sanitize(aid: str, profile: dict | None, answers: dict | None, followups: dict | None) -> dict:
    """Server-side re-validation (gate G3): recompute the plan, keep only answers to visible questions,
    N/A only where allowed, follow-ups only from the selected bank entries with valid options."""
    pl = plan(aid, profile, answers, followups)
    d = assessment(aid)
    allowed = {q["id"]: q for x in pl["dimensions"] for q in x["questions"]}
    ans, dropped = {}, []
    for k, v in _clean_answers(d, answers).items():
        if k not in allowed:
            dropped.append(k)
        elif v == -1 and not allowed[k]["na_allowed"]:
            dropped.append(k)
        else:
            ans[k] = v
    for k in (answers or {}):
        if k not in d["_q"]:
            dropped.append(str(k)[:40])
    fu_ok = {f["id"]: f for f in pl["followups"]}
    fus = {}
    for k, v in (followups or {}).items():
        f = fu_ok.get(k)
        if not f:
            continue
        opts = f["options"]
        if f["multi"] and isinstance(v, list):
            vv = [x for x in v if x in opts]
            if vv:
                fus[k] = vv
        elif v in opts:
            fus[k] = v
    return {"profile": pl["profile"], "answers": ans, "followups": fus, "dropped": sorted(set(dropped)),
            "plan_hash": pl["plan_hash"]}


# --------------------------------------------------------------------------------------------- scoring
PHASES = [
    {"n": 1, "name": "Foundations", "window": "Days 0-90", "start": 0, "end": 3,
     "goal": "Owners, rules and the quick fixes that remove the biggest exposure."},
    {"n": 2, "name": "Build", "window": "Months 3-6", "start": 3, "end": 6,
     "goal": "Controls and capabilities applied to your most important AI uses."},
    {"n": 3, "name": "Embed", "window": "Months 6-12", "start": 6, "end": 12,
     "goal": "Make it routine: monitored, measured and owned across the organisation."},
    {"n": 4, "name": "Assure", "window": "Months 12-18", "start": 12, "end": 18,
     "goal": "Evidence, testing and continuous improvement you can show to others."},
]


def _level(d: dict, s: float) -> dict:
    i = max(k for k, lv in enumerate(d["levels"]) if s >= lv[0])
    return {"name": d["levels"][i][1], "description": d["levels"][i][2], "floor": d["levels"][i][0], "idx": i}


def score(aid: str, profile: dict | None, answers: dict | None, followups: dict | None = None) -> dict:
    """Deterministic result in the same shape as the readiness engine (so the PDF and UI can share code)
    plus suite extras: standards coverage, tools profile, sovereign alternatives, follow-up context."""
    d = assessment(aid)
    clean = sanitize(aid, profile, answers, followups)
    p, ans, fus = clean["profile"], clean["answers"], clean["followups"]
    pl = plan(aid, p, ans, fus)
    ctx = _ctx(p, ans, fus)
    band = p["size_band"]
    weight_dims = {}
    if ctx["signals"]["regulated"] and aid in ("governance", "security"):
        weight_dims = {"risk": 1.4, "data": 1.3, "lifecycle": 1.2}
    dims, findings, strengths, recs, na = [], [], [], [], []
    answered = total = 0
    for x in pl["dimensions"]:
        dim = next(y for y in d["dimensions"] if y["id"] == x["id"])
        num = den = 0.0
        for qv in x["questions"]:
            q = d["_q"][qv["id"]][1]
            v = ans.get(q["id"])
            if v == -1:
                na.append(q["id"])
                continue
            total += 1
            if v is None:
                v = 0
            else:
                answered += 1
            num += v * q["weight"]
            den += 4 * q["weight"]
            r = q["rec"]
            rv = r.get("variants", {}).get(band)
            title, action = (rv[0], rv[1]) if rv else (r["title"], r["action"])
            base = {"id": q["id"], "dimension": x["id"], "dimension_name": x["name"], "title": title,
                    "action": action, "effort": r["effort"], "maps_to": q["maps_to"]}
            if v <= 1:
                findings.append({"dimension": x["id"], "dimension_name": x["name"], "qid": q["id"], "question": qv["text"],
                                 "answer": v, "severity": "high" if v == 0 else "medium", "maps_to": q["maps_to"]})
                recs.append(base | {"impact": r["impact"], "phase": r["phase"],
                                    "priority": round(r["impact"] * (2 if v == 0 else 1.5) * weight_dims.get(x["id"], 1) / r["effort"], 2)})
            elif v == 2:
                recs.append(base | {"impact": max(1, r["impact"] - 1), "phase": min(4, r["phase"] + 1),
                                    "priority": round(max(1, r["impact"] - 1) * weight_dims.get(x["id"], 1) / r["effort"], 2)})
            else:
                strengths.append({"dimension": x["id"], "dimension_name": x["name"], "qid": q["id"], "question": qv["text"],
                                  "answer": v})
        if den == 0:
            continue
        sc = round(num / den * 100, 1)
        lv = _level(d, sc)
        dims.append({"id": x["id"], "name": x["name"], "color": x["color"], "score": sc, "level": lv["name"],
                     "level_idx": lv["idx"], "weight": weight_dims.get(x["id"], 1.0), "kpi": dim["kpi"]})
    tw = sum(x["weight"] for x in dims) or 1
    overall = round(sum(x["score"] * x["weight"] for x in dims) / tw, 1) if dims else 0.0
    recs.sort(key=lambda r: (-r["priority"], r["phase"], r["id"]))
    quick = [r for r in recs if r["effort"] == 1 and r["impact"] >= 2][:5]
    roadmap = []
    for ph in PHASES:
        items = [r for r in recs if r["phase"] == ph["n"]]
        roadmap.append({**ph, "items": items[:6], "overflow": max(0, len(items) - 6)})
    # Unanswered visible questions are scored as the lowest level, so risks see them the same way.
    filled = {q["id"]: 0 for x in pl["dimensions"] for q in x["questions"]} | ans
    rctx = _ctx(p, filled, fus)
    risks = [{"id": r["id"], "title": r["title"], "detail": r["detail"], "severity": r["severity"]}
             for r in d.get("risks", []) if holds(r["when"], rctx)]
    risks.sort(key=lambda r: (r["severity"] != "high", r["id"]))
    kpis = [{"dim_id": x["id"], "dimension": x["name"], "kpi": x["kpi"]} for x in sorted(dims, key=lambda y: y["score"])[:3]]
    notes = []
    if answered < total:
        notes.append({"key": "unanswered", "n": total - answered,
                      "text": f"{total - answered} question(s) were not answered and were scored as the lowest level."})
    if pl["hidden"]:
        notes.append({"key": "tailored", "n": len(pl["hidden"]),
                      "text": f"{len(pl['hidden'])} question(s) were skipped because they do not apply to your profile; "
                              "weights were renormalised."})
    if na:
        notes.append({"key": "na", "n": len(na), "text": f"{len(na)} question(s) were marked not applicable."})
    if weight_dims:
        notes.append({"key": "regulated", "industry": p["industry"],
                      "text": f"{p['industry']} is a regulated sector: risk and data dimensions carry extra weight."})
    return {
        "assessment": aid, "assessment_title": d["title"], "version": d["version"],
        "overall": overall, "level": _level(d, overall), "dimensions": dims, "findings": findings,
        "strengths": strengths, "recommendations": recs, "roadmap": roadmap, "quick_wins": quick, "risks": risks,
        "kpis": kpis, "answered": answered, "total": total, "notes": notes,
        "levels": [{"floor": f, "name": n, "description": t} for f, n, t in d["levels"]],
        "standards": coverage(aid, pl, ans), "tools": tools_profile(p), "alternatives": alternatives(p),
        "followups": [{"id": k, "text": d["_fu"][k]["text"], "answer": v} for k, v in fus.items()],
        "hidden": pl["hidden"], "signals": pl["signals"], "profile": p, "dropped": clean["dropped"],
        "plan_hash": pl["plan_hash"],
    }


def coverage(aid: str, pl: dict, ans: dict) -> list[dict]:
    """Per standard: which controls the visible questions evidence, and their status."""
    d, o = assessment(aid), ontology()
    by_control: dict = {}
    for x in pl["dimensions"]:
        for q in x["questions"]:
            for c in q["maps_to"]:
                by_control.setdefault(c, []).append(ans.get(q["id"], 0))
    out = []
    touched = {o["controls"][c]["standard"] for c in by_control}
    for sid in d["standards"] + sorted(touched - set(d["standards"])):   # never drop evidence (R3)
        rows = []
        for cid, c in o["controls"].items():
            if c["standard"] != sid or cid not in by_control:
                continue
            vals = [v for v in by_control[cid] if v >= 0]
            if not vals:
                status = "n/a"
            else:
                m = sum(vals) / len(vals)
                status = "in place" if m >= 3 else "partial" if m >= 2 else "gap"
            rows.append({"control": cid, "clause": c["clause"], "title": c["title"], "status": status})
        st = o["standards"][sid]
        out.append({"standard": sid, "name": st["name"] if isinstance(st, dict) else str(st), "controls": rows,
                    "gaps": sum(r["status"] == "gap" for r in rows), "partial": sum(r["status"] == "partial" for r in rows),
                    "in_place": sum(r["status"] == "in place" for r in rows)})
    return out


def tools_profile(p: dict) -> list[dict]:
    cat = catalog()["by_id"]
    out = []
    for tid in p["tools"]:
        t = cat[tid]
        out.append(chip_view(t, p) | {"group": t["group"], "fit": size_fit(t, p["size_band"]),
                                      "cost_ok": cost_fit(t, p["size_band"])})
    for c in p["custom_tools"]:
        out.append({"id": None, "name": c, "category": "Other (typed)", "custom": True})
    return out


def alternatives(p: dict) -> list[dict]:
    """For each selected tool under US jurisdiction: up to 3 European or self-hostable tools in the same
    category that fit the company's size and budget."""
    cat = catalog()
    band = p["size_band"]
    out = []
    for tid in p["tools"]:
        t = cat["by_id"][tid]
        if not t["cloud_act"]:
            continue
        pool = [c for c in cat["tools"] if c["id"] != tid and c["group"] == t["group"]
                and jurisdiction(c["hq"]) in ("eu", "europe", "self") and size_fit(c, band) == "ok" and cost_fit(c, band)]
        cands = [c for c in pool if c["category"] == t["category"]] or \
                [c for c in pool if set(c["tags"]) & (set(t["tags"]) - {"sso"}) and c["category"] not in ("Translation",)]
        cands.sort(key=lambda c: (-prior(c, p), c["name"]))
        if cands:
            out.append({"for": t["name"], "for_id": tid, "category": t["category"],
                        "options": [{"id": c["id"], "name": c["name"], "jurisdiction": jurisdiction(c["hq"]),
                                     "hq": c["hq"], "open_source": c["open_source"], "self_hostable": c["self_hostable"],
                                     "cost_tier": c["cost_tier"]} for c in cands[:3]]})
    return out


def public_definition(aid: str) -> dict:
    d = copy.deepcopy(assessment(aid))
    d.pop("_q"), d.pop("_fu")
    for dim in d["dimensions"]:
        for q in dim["questions"]:
            q.pop("rec", None)
    d.pop("risks", None)
    return d
