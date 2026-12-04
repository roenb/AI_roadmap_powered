"""Deterministic AI-readiness model: questions, scoring, findings, recommendations and a phased roadmap.

This is the analytical core. It never needs a model, so a report can always be produced; the council
(see inference.py) adds narrative and challenge on top of it, labelled with the model that wrote it.
Answers are 0..4 (0 = not at all / unknown, 4 = fully in place and measured).
"""
from __future__ import annotations

from dataclasses import dataclass, field

SCALE = [
    {"v": 0, "label": "Not started", "hint": "Nothing in place, or we don't know"},
    {"v": 1, "label": "Ad hoc", "hint": "Individuals do it informally"},
    {"v": 2, "label": "Defined", "hint": "Agreed approach in parts of the business"},
    {"v": 3, "label": "Managed", "hint": "Company-wide, owned and resourced"},
    {"v": 4, "label": "Optimised", "hint": "Measured and continuously improved"},
]

# Each question: id, text, and the recommendation fired when the answer is weak (<= 1) or partial (== 2).
# rec: (title, action, effort 1-3, impact 1-3, phase 1-4)
DIMENSIONS = [
    {
        "id": "strategy", "name": "Strategy & Leadership", "icon": "compass", "color": "#6366F1",
        "story": "Do you know why you are doing AI, and who owns it?",
        "questions": [
            {"id": "s1", "text": "There is a written AI strategy tied to business objectives.",
             "rec": ("Write a one-page AI strategy", "Tie 3 business objectives to measurable AI outcomes; get it signed off by the leadership team.", 1, 3, 1)},
            {"id": "s2", "text": "An executive sponsor owns AI outcomes and budget.",
             "rec": ("Name an executive AI sponsor", "Appoint one accountable executive with a ring-fenced budget and a quarterly review.", 1, 3, 1)},
            {"id": "s3", "text": "AI initiatives are prioritised with a value/effort framework.",
             "rec": ("Stand up a use-case portfolio", "Score every candidate use case on value, feasibility and risk; fund the top three.", 1, 2, 1)},
            {"id": "s4", "text": "AI investment is tracked against realised business value.",
             "rec": ("Track AI value like any investment", "Baseline each use case before launch and report realised value monthly.", 2, 2, 2)},
        ],
    },
    {
        "id": "data", "name": "Data Foundations", "icon": "database", "color": "#0EA5E9",
        "story": "AI is only as good as the data you can find, trust and use.",
        "questions": [
            {"id": "d1", "text": "Key business data is catalogued with clear owners.",
             "rec": ("Catalogue critical data domains", "List the 10 data sets your top use cases need, with owner, location and access route.", 2, 3, 1)},
            {"id": "d2", "text": "Data quality is measured and issues are fixed at the source.",
             "rec": ("Introduce data-quality checks", "Add automated completeness and freshness checks on the data feeding your first use cases.", 2, 3, 2)},
            {"id": "d3", "text": "Teams can access the data they need in hours, not weeks.",
             "rec": ("Shorten data access", "Create a governed self-service path (request, approve, provision) with a 48-hour target.", 2, 2, 2)},
            {"id": "d4", "text": "Unstructured knowledge (documents, tickets, email) is searchable.",
             "rec": ("Index your unstructured knowledge", "Pick one knowledge base and make it searchable with access controls - the base for retrieval-augmented AI.", 2, 3, 2)},
        ],
    },
    {
        "id": "tech", "name": "Technology & Infrastructure", "icon": "cpu", "color": "#14B8A6",
        "story": "Can you run AI securely, at the right cost, where your data lives?",
        "questions": [
            {"id": "t1", "text": "We have an approved platform to build and run AI workloads.",
             "rec": ("Choose an approved AI platform", "Select one cloud or on-premises stack for experimentation and production, with security sign-off.", 2, 3, 1)},
            {"id": "t2", "text": "We can run models on-premises or in a private environment when data requires it.",
             "rec": ("Enable private model hosting", "Stand up a local LLM endpoint (e.g. gpt-oss on a GPU server) for data that must not leave your network.", 2, 3, 2)},
            {"id": "t3", "text": "Core systems expose APIs that AI services can integrate with.",
             "rec": ("Open integration paths", "Expose the two systems your first use case needs through documented, authenticated APIs.", 3, 2, 2)},
            {"id": "t4", "text": "AI systems are monitored for cost, latency and quality in production.",
             "rec": ("Add AI observability", "Log every model call with cost, latency and outcome; alert on drift and spend.", 2, 2, 3)},
        ],
    },
    {
        "id": "talent", "name": "Talent & Culture", "icon": "users", "color": "#F59E0B",
        "story": "People adopt what they understand and trust.",
        "questions": [
            {"id": "p1", "text": "Staff have had practical training on using AI tools safely.",
             "rec": ("Run AI literacy training", "Two-hour hands-on sessions for all staff on safe, effective use of approved AI tools.", 1, 3, 1)},
            {"id": "p2", "text": "We have (or can access) people who build and maintain AI solutions.",
             "rec": ("Secure AI build capacity", "Combine a small internal core (2-3 people) with a partner for surge capacity.", 2, 3, 1)},
            {"id": "p3", "text": "Business teams co-design AI solutions with technical teams.",
             "rec": ("Form fusion teams", "Pair a business owner with a builder for every use case; they share the success metric.", 1, 2, 2)},
            {"id": "p4", "text": "Leaders actively communicate how AI changes roles and work.",
             "rec": ("Lead the change story", "Publish how roles evolve with AI, what is protected and how people will be supported.", 1, 2, 2)},
        ],
    },
    {
        "id": "governance", "name": "Governance, Risk & Compliance", "icon": "shield", "color": "#EF4444",
        "story": "Trust is the licence to operate AI.",
        "questions": [
            {"id": "g1", "text": "There is an AI use policy covering acceptable use and data handling.",
             "rec": ("Publish an AI acceptable-use policy", "Define what data may go to which AI tools, approved tools, and how to report issues.", 1, 3, 1)},
            {"id": "g2", "text": "AI use cases are risk-assessed before launch (incl. EU AI Act class).",
             "rec": ("Introduce an AI risk assessment", "A lightweight pre-launch review: risk class, data, human oversight, fallback. Record it.", 1, 3, 1)},
            {"id": "g3", "text": "Sensitive data is protected before it reaches any model (redaction, residency).",
             "rec": ("Protect data before it reaches models", "Redact secrets and personal data automatically and route sensitive work to private models.", 2, 3, 1)},
            {"id": "g4", "text": "AI decisions and model calls are logged and auditable.",
             "rec": ("Make AI auditable", "Keep tamper-evident logs of prompts, outputs, approvals and model versions for every AI process.", 2, 2, 2)},
        ],
    },
    {
        "id": "value", "name": "Use Cases & Value", "icon": "rocket", "color": "#22C55E",
        "story": "Readiness only matters when it turns into results.",
        "questions": [
            {"id": "v1", "text": "We have identified specific, high-value AI use cases.",
             "rec": ("Run a use-case discovery workshop", "Half-day workshop per function to surface and size 10-15 candidate use cases.", 1, 3, 1)},
            {"id": "v2", "text": "At least one AI use case is live in production.",
             "rec": ("Ship a first production use case", "Take the best-scoring use case from pilot to production within 90 days, with a named owner.", 2, 3, 2)},
            {"id": "v3", "text": "Successful pilots are scaled with a repeatable process.",
             "rec": ("Create a pilot-to-scale playbook", "Define the gates (value, risk, ops readiness) every pilot passes to scale.", 2, 2, 3)},
            {"id": "v4", "text": "AI is embedded in customer-facing products or services.",
             "rec": ("Bring AI to customers", "Design one customer-facing AI feature with clear disclosure and a human escalation path.", 3, 3, 3)},
        ],
    },
]

DIM_BY_ID = {d["id"]: d for d in DIMENSIONS}
Q_BY_ID = {q["id"]: (d, q) for d in DIMENSIONS for q in d["questions"]}

INDUSTRIES = ["Financial services", "Healthcare & life sciences", "Manufacturing", "Retail & e-commerce",
              "Professional services", "Technology & software", "Public sector", "Energy & utilities",
              "Logistics & transport", "Other"]
REGULATED = {"Financial services", "Healthcare & life sciences", "Public sector", "Energy & utilities"}
SIZES = ["1-49", "50-249", "250-999", "1,000-4,999", "5,000+"]

LEVELS = [
    (0, "Exploring", "AI is an idea, not yet a capability."),
    (20, "Emerging", "Pockets of experimentation without shared foundations."),
    (40, "Developing", "Foundations are forming; value is not yet repeatable."),
    (60, "Scaling", "AI delivers value and the organisation is learning to repeat it."),
    (80, "Leading", "AI is a managed, measured, differentiating capability."),
]

PHASES = [
    {"n": 1, "name": "Foundations", "window": "Days 0-90", "start": 0, "end": 3,
     "goal": "Ownership, policy, data access and one safe platform."},
    {"n": 2, "name": "Prove value", "window": "Months 3-6", "start": 3, "end": 6,
     "goal": "First use case in production with measured value."},
    {"n": 3, "name": "Scale", "window": "Months 6-12", "start": 6, "end": 12,
     "goal": "A repeatable path from pilot to production."},
    {"n": 4, "name": "Differentiate", "window": "Months 12-18", "start": 12, "end": 18,
     "goal": "AI embedded in products, operations and decisions."},
]


def _level_idx(score: float) -> int:
    return max(i for i, lv in enumerate(LEVELS) if score >= lv[0])


def level_for(score: float) -> dict:
    i = _level_idx(score)
    return {"name": LEVELS[i][1], "description": LEVELS[i][2], "floor": LEVELS[i][0], "idx": i}


def weights_for(industry: str) -> dict:
    w = {d["id"]: 1.0 for d in DIMENSIONS}
    if industry in REGULATED:
        w["governance"] = 1.5
        w["data"] = 1.2
    if industry in ("Technology & software", "Retail & e-commerce"):
        w["value"] = 1.3
        w["tech"] = 1.2
    return w


@dataclass
class Result:
    overall: float
    level: dict
    dimensions: list
    findings: list
    strengths: list
    recommendations: list
    roadmap: list
    quick_wins: list
    risks: list
    kpis: list
    answered: int
    total: int
    notes: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return dict(self.__dict__)


def _clamp(v) -> int | None:
    try:
        iv = int(v)
    except (TypeError, ValueError):
        return None
    return max(0, min(4, iv))


def score(answers: dict, profile: dict | None = None) -> Result:
    profile = profile or {}
    industry = profile.get("industry", "")
    residency = profile.get("data_residency", "cloud_ok")
    w = weights_for(industry)
    dims, findings, strengths, recs = [], [], [], []
    answered = 0
    for d in DIMENSIONS:
        vals = []
        for q in d["questions"]:
            v = _clamp(answers.get(q["id"]))
            if v is None:
                v = 0                         # unanswered counts as "not started" - stated in the report
            else:
                answered += 1
            vals.append(v)
            title, action, effort, impact, phase = q["rec"]
            if v <= 1:
                findings.append({"dimension": d["id"], "dimension_name": d["name"], "qid": q["id"], "question": q["text"],
                                 "answer": v, "severity": "high" if v == 0 else "medium"})
                recs.append({"id": q["id"], "dimension": d["id"], "dimension_name": d["name"], "title": title,
                             "action": action, "effort": effort, "impact": impact, "phase": phase,
                             "priority": round(impact * (2 if v == 0 else 1.5) * w[d["id"]] / effort, 2)})
            elif v == 2:
                recs.append({"id": q["id"], "dimension": d["id"], "dimension_name": d["name"], "title": title,
                             "action": action, "effort": effort, "impact": max(1, impact - 1),
                             "phase": min(4, phase + 1),
                             "priority": round(max(1, impact - 1) * w[d["id"]] / effort, 2)})
            else:
                strengths.append({"dimension": d["id"], "dimension_name": d["name"], "qid": q["id"], "question": q["text"], "answer": v})
        sc = round(sum(vals) / (4 * len(vals)) * 100, 1)
        dims.append({"id": d["id"], "name": d["name"], "color": d["color"], "score": sc,
                     "level": level_for(sc)["name"], "level_idx": _level_idx(sc), "weight": w[d["id"]]})

    total_w = sum(x["weight"] for x in dims)
    overall = round(sum(x["score"] * x["weight"] for x in dims) / total_w, 1)

    # Dependency rule: nothing scales before governance and data foundations exist.
    gov = next(x for x in dims if x["id"] == "governance")["score"]
    data = next(x for x in dims if x["id"] == "data")["score"]
    for r in recs:
        if r["dimension"] in ("value", "tech") and r["phase"] < 3 and (gov < 40 or data < 40) and r["effort"] >= 2:
            r["phase"] = min(4, r["phase"] + 1)
            r["deferred_reason"] = "waits for governance/data foundations"
            r["deferred"] = True
    if residency == "local_only":
        for r in recs:
            if r["id"] == "t2":
                r["phase"], r["priority"] = 1, r["priority"] + 2
                r["note"] = "Your data must stay on-premises: private model hosting is a prerequisite."
                r["note_key"] = "rec_note_t2"

    recs.sort(key=lambda r: (-r["priority"], r["phase"]))
    quick_wins = [r for r in recs if r["effort"] == 1 and r["impact"] >= 2][:5]

    roadmap = []
    for p in PHASES:
        items = [r for r in recs if r["phase"] == p["n"]]
        roadmap.append({**p, "items": items[:6], "overflow": max(0, len(items) - 6)})

    risks = _risks(dims, answers, profile)
    kpis = _kpis(dims)
    notes = []
    n_total = sum(len(d["questions"]) for d in DIMENSIONS)
    if answered < n_total:
        notes.append({"key": "unanswered", "n": n_total - answered,
                      "text": f"{n_total - answered} question(s) were not answered and were scored as 'Not started'."})
    if industry in REGULATED:
        notes.append({"key": "regulated", "industry": industry,
                      "text": f"{industry} is a regulated sector: governance is weighted x1.5 and data x1.2 in the overall score."})
    return Result(overall=overall, level=level_for(overall), dimensions=dims, findings=findings,
                  strengths=strengths, recommendations=recs, roadmap=roadmap, quick_wins=quick_wins,
                  risks=risks, kpis=kpis, answered=answered,
                  total=sum(len(d["questions"]) for d in DIMENSIONS), notes=notes)


def _risks(dims: list, answers: dict, profile: dict) -> list:
    s = {d["id"]: d["score"] for d in dims}
    out = []
    if s["governance"] < 40 and s["value"] >= 40:
        out.append(("uncontrolled", "Uncontrolled AI use", "Use cases are moving faster than the rules that govern them: a data-leak or compliance incident is likely before controls catch up.", "high"))
    if _clamp(answers.get("g3")) in (0, 1, None):
        out.append(("leak", "Sensitive data reaching public models", "Without redaction or residency controls, staff can paste customer or personal data into external AI tools.", "high"))
    if s["data"] < 40:
        out.append(("quality", "Low-quality outputs", "Weak data foundations mean AI outputs will be inconsistent; early pilots may fail for data reasons and erode confidence.", "medium"))
    if s["strategy"] < 40:
        out.append(("scatter", "Scattered investment", "Without a sponsor and portfolio, spend spreads over many small experiments with no path to value.", "medium"))
    if s["talent"] < 40:
        out.append(("adoption", "Adoption gap", "Tools may be deployed but not used: people need training and a clear change story.", "medium"))
    if profile.get("industry") in REGULATED and _clamp(answers.get("g2")) in (0, 1, None):
        out.append(("regulatory", "Regulatory exposure", "Regulated sectors need documented risk classification (e.g. EU AI Act) before deploying AI that affects customers.", "high"))
    if s["tech"] < 40 and profile.get("data_residency") == "local_only":
        out.append(("nohost", "No compliant place to run AI", "Data must stay on-premises but there is no private model hosting yet - AI work will stall or go around the rules.", "high"))
    return [{"id": i, "title": t, "detail": d, "severity": sev} for i, t, d, sev in out][:6]


def _kpis(dims: list) -> list:
    weakest = sorted(dims, key=lambda d: d["score"])[:3]
    lib = {
        "strategy": "AI initiatives with a named owner and baseline (target 100%)",
        "data": "Days from data request to access (target < 2)",
        "tech": "AI workloads running on approved platforms (target 100%)",
        "talent": "Staff trained on safe AI use (target 80% in 6 months)",
        "governance": "AI use cases with a recorded risk assessment (target 100%)",
        "value": "Use cases in production with measured value (target 3 in 12 months)",
    }
    return [{"dim_id": d["id"], "dimension": d["name"], "kpi": lib[d["id"]]} for d in weakest]


def questionnaire() -> dict:
    """What the UI needs to render the assessment."""
    return {"scale": SCALE, "dimensions": [{k: d[k] for k in ("id", "name", "icon", "color", "story", "questions")}
                                           | {"questions": [{"id": q["id"], "text": q["text"]} for q in d["questions"]]}
                                           for d in DIMENSIONS],
            "industries": INDUSTRIES, "sizes": SIZES, "phases": PHASES, "levels": [
                {"floor": f, "name": n, "description": t} for f, n, t in LEVELS]}
