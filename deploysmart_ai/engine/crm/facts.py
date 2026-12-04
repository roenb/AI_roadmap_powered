"""What DeploySmart tells a CRM about an assessment: facts only, built from the stored record. No model output and no
free text the customer typed (the "problem" or "goals" fields, uploaded files) ever leaves through a connector.

Topics are the shared vocabulary with SmartSignal: put the same ids on insights/content so the bridge can match them.
  - standard ids, lower case: euaia, gdpr, iso42001, nis2, owaspllm, ... (from the controls each gap maps to)
  - glossary ids found in the gap questions: prompt_injection, dpia, fria, cloud_act, ai_literacy, ...
  - <assessment>.<dimension> of every dimension below 60: security.inventory, governance.risk, ...
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

SIZE_BANDS = ((9, "micro"), (49, "small"), (249, "medium"), (10**9, "large"))


def _level(r: dict) -> tuple[str, Optional[int]]:
    lv = r.get("level")
    if isinstance(lv, dict):
        return str(lv.get("name") or ""), lv.get("idx") if isinstance(lv.get("idx"), int) else None
    return str(lv or ""), None


def _band(emp: Any) -> str:
    if not isinstance(emp, int):
        return ""
    return next(b for lim, b in SIZE_BANDS if emp <= lim)


def topics(result: dict) -> List[str]:
    out = set()
    kind = result.get("assessment") or "readiness"
    for f in result.get("findings") or []:
        for c in f.get("maps_to") or []:
            out.add(str(c).split("-", 1)[0].lower())
    for d in result.get("dimensions") or []:
        if isinstance(d.get("score"), (int, float)) and d["score"] < 60 and d.get("id"):
            out.add(f"{kind}.{d['id']}")
    try:
        from ..suite import l10n
        text = " ".join(str(f.get("question", "")) for f in result.get("findings") or []).lower()
        for g in l10n.glossary("en"):
            if any(re.search(r"\b" + re.escape(a.lower()) + r"\b", text) for a in g.get("aliases") or []):
                out.add(g["id"])
    except Exception:  # noqa: BLE001  topics are best effort
        pass
    base = sorted(t for t in out if re.match(r"^[a-z0-9_.-]{1,40}$", t))
    # IAIso 5: one marker + at most the 3 weakest gap layers, appended last so they never push the standards and
    # dimension topics out of the bridge's 30-topic / 255-character limits (found in the live chain, R6).
    i5 = result.get("iaiso5") or {}
    if i5.get("layers"):
        gaps = sorted((x for x in i5["layers"] if x.get("status") == "gap"), key=lambda x: (x.get("score") or 0, x["id"]))
        base += ["iaiso5"] + ["iaiso5." + str(x["id"]).lower() for x in gaps[:3]]
    return base


def build(a: dict, public_url: str, booking: Optional[dict] = None) -> dict:
    """The assessment as the connectors and the bridge expect it (see bridge SALES_API.md, POST /leads/assessment)."""
    p, r = a.get("profile") or {}, a.get("result") or {}
    name = str(p.get("name") or "").strip().split()
    level, idx = _level(r)
    findings = sorted(r.get("findings") or [], key=lambda f: (f.get("answer", 4), f.get("severity") != "high"))
    sp = p.get("suite") or {}
    emp = sp.get("employees") if isinstance(sp.get("employees"), int) else None
    stds = []
    for s in r.get("standards") or []:
        ctl = s.get("controls") or []
        if ctl:
            stds.append({"id": s.get("standard"), "coverage": round(sum(1 for c in ctl if c.get("status") == "in place") / len(ctl), 3)})
    i5 = r.get("iaiso5") or {}
    if isinstance(i5.get("overall"), (int, float)):
        stds.append({"id": "IAISO5", "coverage": round(i5["overall"] / 100, 3)})
    created = a.get("created") or datetime.now(timezone.utc).isoformat()
    return {
        "assessment_id": a["id"], "assessment": r.get("assessment") or p.get("assessment") or "readiness",
        "title": r.get("assessment_title") or "AI Readiness", "lang": p.get("lang") or "en",
        "completed_at": _iso(created),
        "person": {"email": p.get("email", ""), "first_name": " ".join(name[:-1]) if len(name) > 1 else "",
                   "last_name": name[-1] if name else "", "company": p.get("company", ""), "role": p.get("role", ""),
                   "country": p.get("country", ""), "lang": p.get("lang") or "en"},
        "profile": {"employees": emp, "size_band": _band(emp), "region": sp.get("region") or "", "industry": p.get("industry") or ""},
        "result": {"overall": float(r.get("overall") or 0), "level": level, "level_index": idx,
                   "dimensions": [{"id": d.get("id"), "name": d.get("name"), "score": d.get("score")} for d in r.get("dimensions") or []],
                   "top_gaps": [{"id": f.get("qid"), "title": _gap_title(f, r), "dimension": f.get("dimension"), "score": f.get("answer")}
                                for f in findings[:5]],
                   "topics": topics(r), "standards": stds,
                   **({"iaiso5": {"framework": i5.get("framework"), "overall": i5.get("overall"), "status": i5.get("overall_status"),
                                  "layers": [{"id": x["id"], "status": x["status"], "score": x["score"]} for x in i5.get("layers") or []],
                                  "invariants": [{"id": x["id"], "status": x["status"], "score": x["score"]} for x in i5.get("invariants") or []]}}
                      if i5.get("layers") else {})},
        "consent": {"report": True, "contact": True, "marketing": bool(p.get("marketing_opt_in"))},
        "booking": booking,
        "report_ref": a["id"].upper(),
        "evidence": {"origin": "deploysmart",
                     "url": f"{public_url}/api/assessments/{a['id']}/report.pdf?t={a.get('token', '')}" if public_url else None},
    }


def _gap_title(f: dict, r: dict) -> str:
    """The catalogue title of the recommendation for this gap (fixed DeploySmart text), else the dimension name."""
    for rec in r.get("recommendations") or []:
        if rec.get("id") == f.get("qid"):
            return str(rec.get("title") or "")[:160]
    return str(f.get("dimension_name") or f.get("qid") or "")[:160]


def _iso(v: str) -> str:
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
        d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def summary_text(f: dict) -> str:
    """Plain text for CRMs without custom fields (HubSpot note, Pipedrive note, ...): facts only."""
    r = f["result"]
    lines = [f"DeploySmart {f['title']} - {r['overall']:.0f}/100, level {r['level'] or '-'} ({f['completed_at'][:10]})",
             "Top gaps: " + "; ".join(g["title"] for g in r["top_gaps"][:3] if g["title"]),
             "Dimensions: " + ", ".join(f"{d['name']} {d['score']:.0f}" for d in r["dimensions"] if isinstance(d.get("score"), (int, float))),
             "Topics: " + ", ".join(r["topics"][:12])]
    if r.get("iaiso5") and r["iaiso5"].get("overall") is not None:
        i5 = r["iaiso5"]
        lines.append(f"IAIso 5 containment: {i5['overall']:.0f}/100 ({i5['status']}); gaps: "
                     + (", ".join(x["id"] for x in i5["layers"] + i5["invariants"] if x["status"] == "gap") or "none"))
    if f.get("booking") and f["booking"].get("start_utc"):
        lines.append(f"Review call: {f['booking']['start_utc']}")
    if (f.get("evidence") or {}).get("url"):
        lines.append(f"Report: {f['evidence']['url']}")
    lines.append(f"Reference {f['report_ref']}. Generated by DeploySmart; no model output is included in this note.")
    return "\n".join(lines)


def evidence_zip(a: dict, f: dict, pdf: Optional[bytes], engine_version: str) -> bytes:
    """evidence-zip/1: every fact with its timestamp and source; the PDF and the facts as JSON, each with its SHA-256."""
    r = a.get("result") or {}
    ts = f["completed_at"]
    facts = [{"id": "overall", "claim": f"Overall {f['title']} score", "value": f["result"]["overall"], "unit": "points (0-100)",
              "as_of": ts, "source_name": f"DeploySmart scoring engine {engine_version}", "retrieved_at": ts}]
    for d in r.get("dimensions") or []:
        facts.append({"id": f"dim.{d.get('id')}", "claim": f"Dimension score: {d.get('name')}", "value": d.get("score"),
                      "unit": "points (0-100)", "as_of": ts, "source_name": f"DeploySmart scoring engine {engine_version}", "retrieved_at": ts})
    answers = a.get("answers") or {}
    by_q = {x.get("qid"): x for x in r.get("findings") or []} | {x.get("qid"): x for x in r.get("strengths") or []}
    for qid, val in sorted(answers.items()):
        x = by_q.get(qid) or {}
        facts.append({"id": f"answer.{qid}", "claim": x.get("question") or qid, "value": val, "unit": "maturity level (0-4)",
                      "as_of": ts, "source_name": "Customer self-assessment answer (DeploySmart form)", "retrieved_at": ts,
                      **({"maps_to": x["maps_to"]} if x.get("maps_to") else {})})
    for s in r.get("standards") or []:
        for c in s.get("controls") or []:
            facts.append({"id": f"control.{c.get('control')}", "claim": f"{s.get('name')} {c.get('clause')}: {c.get('title')}",
                          "value": c.get("status"), "as_of": ts, "source_name": s.get("name") or s.get("standard"),
                          "retrieved_at": ts})
    i5 = r.get("iaiso5") or {}
    for x in (i5.get("layers") or []) + (i5.get("invariants") or []):
        facts.append({"id": f"iaiso5.{x['id']}", "claim": f"{i5.get('framework', 'IAIso')} {x['id']} (mapped from answers {', '.join(x.get('questions') or []) or '-'})",
                      "value": x["status"], "score": x["score"], "unit": "status / points (0-100)", "as_of": ts,
                      "source_name": f"DeploySmart IAIso 5 mapping {engine_version} (self-assessment, not a certification)",
                      "retrieved_at": ts})
    result_json = json.dumps(f, ensure_ascii=False, indent=1, default=str).encode()
    files = [("files/assessment.json", result_json)] + ([("files/report.pdf", pdf)] if pdf else [])
    manifest = {"format": "evidence-zip/1", "generator": f"DeploySmart {engine_version}", "created_at": _iso(datetime.now(timezone.utc).isoformat()),
                "subject": {"assessment_id": a["id"], "assessment": f["assessment"], "company": f["person"]["company"]},
                "facts": facts, "files": [{"path": p, "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)} for p, b in files]}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
        for p_, b in files:
            z.writestr(p_, b)
    return buf.getvalue()


def read_pdf(a: dict) -> Optional[bytes]:
    p = a.get("pdf")
    return Path(p).read_bytes() if p and Path(p).exists() else None


__all__ = ["build", "summary_text", "evidence_zip", "topics", "read_pdf", "Dict"]
