"""Localises the self-service roadmap result (selfservice.analyse) for the results page and the PDF."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).parent


@lru_cache(maxsize=1)
def _doc() -> dict:
    return json.loads((HERE / "i18n.json").read_text(encoding="utf-8"))


def labels(lang: str) -> dict:
    d = _doc()["report"]
    return {**d["en"], **d.get(lang, {})}


def fmt(s: str, **kw) -> str:
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def validate() -> list[str]:
    d = _doc()
    errs = []
    for part in ("report", "form"):
        en = set(d[part]["en"])
        for lg in d["languages"]:
            miss = en - set(d[part].get(lg, {}))
            if miss:
                errs.append(f"{part}.{lg}: missing {sorted(miss)[:5]}")
    return errs


def titles_from(result: dict | None) -> dict:
    """Localised recommendation titles (by id) and dimension names (by 'dim:' + id) from a localised result."""
    out = {r.get("id"): r.get("title") for r in ((result or {}).get("recommendations") or []) if r.get("id")}
    out.update({"dim:" + d["id"]: d.get("name") for d in ((result or {}).get("dimensions") or []) if d.get("id")})
    return out


def localise(lang: str, jp: dict | None, titles: dict | None = None) -> dict | None:
    if not jp or not jp.get("journey"):
        return None
    L = labels(lang)
    j = jp["journey"]
    sname = lambda n: L.get(f"s{n}", str(n)) if n else ""                     # noqa: E731
    journey = {**j, "stage_name": sname(j["stage"]), "self_name": sname(j.get("self_declared")),
               "evidence_name": sname(j["evidence_stage"]), "track_label": L.get("track_" + j["track"], j["track"]),
               "track_lead": L.get("lead_" + j["track"], ""),
               "criteria": [{**c, "label": L.get("sig_" + c["signal"], c["signal"]), "stage_name": sname(c["stage"])}
                            for c in j.get("criteria", [])]}
    if j.get("disagreement") and j.get("self_declared"):
        journey["disagreement_text"] = fmt(L["disagree"], self=journey["self_name"], evidence=journey["evidence_name"],
                                           stage=journey["stage_name"])
    sol = dict(jp.get("solution") or {})
    if sol:
        sol["mode_text"] = (fmt(L["mode_install"], n=sol.get("install_days") or 0)
                            if sol.get("mode") == "documentation_and_installation" else L["mode_doc"])
        sol["phase_labels"] = {str(p): fmt(L["phase"], n=p) for p in (1, 2, 3, 4)}
        tt = titles or {}

        def mod(m):
            tr = (m.get("i18n") or {}).get(lang) or {}
            return {**m, "name": tr.get("name", m["name"]), "description": tr.get("description", m["description"]),
                    "addresses": [tt.get(a["key"], a["title"]) if isinstance(a, dict) else a for a in m.get("addresses", [])]}
        sol["modules"] = [mod(m) for m in sol.get("modules", [])]
        sol["by_phase"] = {k: [mod(m) for m in v] for k, v in (sol.get("by_phase") or {}).items()}
    sv = dict(jp.get("savings") or {})
    if sv:
        seats = next((a["value"] for a in sv.get("assumptions", []) if a["key"] == "seats"), "")
        sv["status_text"] = {"no_selected_saas": L["sav_none"], "prices_pending": L["sav_pending"],
                             "currency_mismatch": L["sav_ccy"]}.get(sv.get("status"), "")
        sv["assumption_text"] = fmt(L["sav_assume"], seats=seats)
        sv["lines"] = [{**ln, "basis_label": (L["sav_customer"] if "customer" in ln.get("basis", "") else L["sav_list"])
                        + ("; " + fmt(L["sav_share"], pct=round(ln.get("replace_share", 1) * 100)) if ln.get("replace_share", 1) < 1 else "")}
                       for ln in sv.get("lines", [])]
        if any(a["key"] == "installation" for a in sv.get("assumptions", [])):
            sv["assumption_text"] += " " + L["sav_install"]
    bench = dict(jp.get("benchmark") or {})
    bench["rows"] = [{**r, "dimension": (titles or {}).get("dim:" + str(r.get("dimension")), r.get("dimension"))}
                     for r in bench.get("rows", [])]
    bench["text"] = fmt(L["bench_src"], source=bench.get("source", ""), n=bench.get("n", "")) if bench.get("available") else L["bench_none"]
    return {**jp, "labels": L, "journey": journey, "solution": sol, "savings": sv, "benchmark": bench,
            "deliverable_labels": [L.get("d_" + d, d) for d in jp.get("deliverables", [])]}
