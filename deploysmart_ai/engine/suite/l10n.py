"""Localisation for the assessment suite. Chrome, titles, dimensions, levels, options and report labels are
translated in all 7 languages; question and recommendation wording is English for now and every
response says so (`content_lang`), so nothing silently falls back."""
from __future__ import annotations

import copy
import json
import re
from functools import lru_cache
from pathlib import Path

from .. import i18n as core

DIR = Path(__file__).resolve().parent / "i18n"
CONTENT = DIR / "content"       # per-language question / follow-up wording (data, escaped on output)


@lru_cache(maxsize=16)
def content(lang: str) -> dict:
    p = CONTENT / f"{core.norm(lang)}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {"q": {}, "fu": {}, "fu_opts": {}}


def _units() -> list[tuple]:
    from . import ASSESSMENT_IDS, assessment
    out = []
    for aid in ASSESSMENT_IDS:
        d = assessment(aid)
        for _, q in d["_q"].values():
            out.append(("q", q["id"], "text"))
            out += [("q", q["id"], b) for b in q.get("variants", {})]
            if q.get("help"):
                out.append(("q", q["id"], "help"))
        out += [("fu", f["id"], None) for f in d.get("followups", [])]
        out += [("dim", x["id"], None) for x in d["dimensions"]]
    return out


def review_status(lang: str) -> dict:
    """Who translated a language and whether native-speaker and legal review have happened (shown to admins and in PDFs)."""
    if core.norm(lang) == "en":
        return {"status": "source"}
    return content(lang).get("review") or {"status": "unknown"}


def content_coverage(lang: str) -> float:
    """Share of question, variant, help and follow-up strings translated for `lang` (1.0 for English)."""
    if core.norm(lang) == "en":
        return 1.0
    c, units = content(lang), _units()
    have = sum(1 for kind, i, k in units if (c["q"].get(i, {}).get(k) if kind == "q" else c.get(kind, {}).get(i)))
    return round(have / len(units), 4)


def _rec_units() -> list[tuple]:
    from . import ASSESSMENT_IDS, assessment
    out = []
    for aid in ASSESSMENT_IDS:
        d = assessment(aid)
        for _, q in d["_q"].values():
            out += [("rec", q["id"], "title"), ("rec", q["id"], "action")]
            if q["rec"].get("variants", {}).get("micro"):
                out += [("rec", q["id"], "micro_title"), ("rec", q["id"], "micro_action")]
        out += [("risk", r["id"], k) for r in d.get("risks", []) for k in ("title", "detail")]
        out += [("kpi", x["id"], None) for x in d["dimensions"]]
    return out


def advice_coverage(lang: str) -> float:
    """Share of recommendation, risk and KPI strings translated for `lang` (1.0 for English)."""
    if core.norm(lang) == "en":
        return 1.0
    c, units = content(lang), _rec_units()
    have = sum(1 for kind, i, k in units if (c.get(kind, {}).get(i, {}).get(k) if k else c.get(kind, {}).get(i)))
    return round(have / len(units), 4)


def content_lang(lang: str) -> str:
    return core.norm(lang) if content_coverage(lang) == 1.0 else "en"


def q_text(lang: str, qid: str, band: str | None, fallback: str, kind: str = "text") -> str:
    from . import assessment, ASSESSMENT_IDS
    c = content(lang)["q"].get(qid, {})
    if kind == "text" and band:
        for aid in ASSESSMENT_IDS:
            q = assessment(aid)["_q"].get(qid)
            if q and band in q[1].get("variants", {}):
                return c.get(band) or fallback
    return c.get(kind) or fallback


_MARKUP = re.compile(r"<\s*[A-Za-z/!?]|&#?\w+;")


def _bad(t: str) -> bool:
    """Markup or entities are refused (plain text only); a bare '<' as in '< 24 h' is fine."""
    return bool(_MARKUP.search(t))


def validate_content() -> list[str]:
    from . import ASSESSMENT_IDS, assessment
    errs0 = []
    for lang in core.SUPPORTED:
        b = bundle(lang)
        if set(b.get("glossary", {})) != set(bundle("en").get("glossary", {})):
            errs0.append(f"glossary {lang}: terms differ from en")
        for gid, g in b.get("glossary", {}).items():
            if _bad(g["term"]) or _bad(g["def"]) or not g.get("aliases") or any(_bad(a) for a in g["aliases"]):
                errs0.append(f"glossary {lang}: bad entry {gid}")
    qids = {q for a in ASSESSMENT_IDS for q in assessment(a)["_q"]}
    fids = {f for a in ASSESSMENT_IDS for f in assessment(a)["_fu"]}
    errs = errs0
    for p in sorted(CONTENT.glob("*.json")) if CONTENT.is_dir() else []:
        c = json.loads(p.read_text(encoding="utf-8"))
        for i, v in c.get("q", {}).items():
            if i not in qids:
                errs.append(f"content {p.name}: unknown question {i}")
            for k, t in v.items():
                if k not in ("text", "help", "micro", "small", "medium", "large", "enterprise") or _bad(t):
                    errs.append(f"content {p.name}: bad entry {i}.{k}")
        for i, t in c.get("fu", {}).items():
            if i not in fids or _bad(t):
                errs.append(f"content {p.name}: bad follow-up {i}")
        rids = {r["id"] for a in ASSESSMENT_IDS for r in assessment(a).get("risks", [])}
        for i, v in c.get("rec", {}).items():
            if i not in qids or any(k not in ("title", "action", "micro_title", "micro_action") or _bad(t)
                                    for k, t in v.items()):
                errs.append(f"content {p.name}: bad recommendation {i}")
        for i, v in c.get("risk", {}).items():
            if i not in rids or any(_bad(t) for t in v.values()):
                errs.append(f"content {p.name}: bad risk {i}")
        from . import ontology
        for i, t in c.get("ctl", {}).items():
            if i not in ontology()["controls"] or _bad(t):
                errs.append(f"content {p.name}: bad control title {i}")
        dids = {x["id"] for a in ASSESSMENT_IDS for x in assessment(a)["dimensions"]}
        for i, t in c.get("kpi", {}).items():
            if i not in dids or _bad(t):
                errs.append(f"content {p.name}: bad kpi {i}")
        for i, t in c.get("dim", {}).items():
            if i not in dids or _bad(t):
                errs.append(f"content {p.name}: bad dimension story {i}")
    return errs


@lru_cache(maxsize=16)
def bundle(lang: str) -> dict:
    lang = core.norm(lang)
    en = json.loads((DIR / "en.json").read_text(encoding="utf-8"))
    if lang == "en":
        return en
    p = DIR / f"{lang}.json"
    return core._merge(en, json.loads(p.read_text(encoding="utf-8"))) if p.is_file() else en


def ui(lang: str) -> dict:
    return bundle(lang)["ui"]


def options(lang: str) -> dict:
    from . import AI_USES, BANDS, INDUSTRIES, REGIONS, RESIDENCY, ROLES
    b = bundle(lang)["options"]
    ind = core.bundle(lang)["content"]["industries"]
    return {"bands": [{"id": x, "label": b["bands"][x]} for x in BANDS],
            "roles": [{"id": x, "label": b["roles"][x]} for x in ROLES],
            "residency": [{"id": x, "label": b["residency"][x]} for x in RESIDENCY],
            "regions": [{"id": x, "label": b["regions"][x]} for x in REGIONS],
            "uses": [{"id": x, "label": b["uses"][x], "high": bool(v.get("high"))} for x, v in AI_USES.items()],
            "industries": [{"id": x, "label": ind[i] if i < len(ind) else x} for i, x in enumerate(INDUSTRIES)],
            "groups": b["groups"], "reasons": b["reasons"], "fu_options": b["fu_options"]}


def _a(lang: str, aid: str) -> dict:
    return bundle(lang)["assessments"].get(aid, {})


def listing(lang: str, items: list) -> list:
    out = copy.deepcopy(items)
    for it in out:
        a = _a(lang, it["id"])
        it.update({k: a[k] for k in ("title", "subtitle", "story") if k in a})
        it["dimensions"] = list(a.get("dims", {}).values()) or it["dimensions"]
        it["content_lang"] = content_lang(lang)
        if a.get("scale"):
            it["scale"] = [{"v": i, "label": x[0], "hint": x[1]} for i, x in enumerate(a["scale"])]
    return out


def definition(lang: str, d: dict) -> dict:
    d = copy.deepcopy(d)
    a = _a(lang, d["id"])
    d.update({k: a[k] for k in ("title", "subtitle", "story", "cover") if k in a})
    for dim in d["dimensions"]:
        dim["name"] = a.get("dims", {}).get(dim["id"], dim["name"])
    if a.get("levels"):
        d["levels"] = [[lv[0], *a["levels"][i]] for i, lv in enumerate(d["levels"])]
    d["content_lang"] = content_lang(lang)
    return d


def control_title(lang: str, cid: str, fallback: str) -> str:
    return content(lang).get("ctl", {}).get(cid) or fallback


def std_short(lang: str, sid: str) -> str:
    return bundle(lang).get("standards_short", {}).get(sid) or sid


def clause(lang: str, text: str) -> str:
    """Clause references stay recognisable: codes are kept, words like 'Art.'/'Annex' are localised, and
    clauses that are only an English label (e.g. Business Model Canvas blocks) are dropped (the title says it)."""
    if not re.search(r"\d", text) and not re.fullmatch(r"[A-Z]{2,}", text):
        return ""
    if core.norm(lang) == "en":
        return text
    out = text
    if core.norm(lang) == "zh":
        out = re.sub(r"Art\. (\d+)", r"第 \1 条", out)
    for en, loc in bundle(lang).get("clause_words", {}).items():
        out = re.sub(rf"\b{re.escape(en)}(?=\s|$)" if not en.endswith(".") else re.escape(en), loc, out)
    return out


def refs(lang: str, ids: list) -> list:
    """'Why we ask' references: standard short name, clause and localised control title."""
    from . import ontology
    o = ontology()["controls"]
    return [{"id": c, "standard": std_short(lang, o[c]["standard"]), "clause": clause(lang, o[c]["clause"]),
             "title": control_title(lang, c, o[c]["title"])} for c in ids if c in o]


def glossary(lang: str) -> list:
    return [{"id": k, **v} for k, v in bundle(lang).get("glossary", {}).items()]


def plan(lang: str, pl: dict) -> dict:
    pl = copy.deepcopy(pl)
    a, o = _a(lang, pl["assessment"]), bundle(lang)["options"]
    band = pl["profile"]["size_band"]
    for dim in pl["dimensions"]:
        dim["name"] = a.get("dims", {}).get(dim["id"], dim["name"])
        dim["story"] = content(lang).get("dim", {}).get(dim["id"]) or dim["story"]
        for q in dim["questions"]:
            q["text"] = q_text(lang, q["id"], q.get("variant") and band, q["text"])
            q["refs"] = refs(lang, q["maps_to"])
            if q.get("help"):
                q["help"] = q_text(lang, q["id"], None, q["help"], "help")
    for h in pl["hidden"]:
        h["text"] = q_text(lang, h["id"], band, h["text"])
    for g in pl["tool_groups"]:
        g["label_en"] = g["label"]                      # the ranker prompt is always built from English labels
        g["label"] = o["groups"].get(g["id"], g["label"])
    for h in pl["hidden"]:
        h["reason_text"] = o["reasons"].get(h["reason"], h["reason"])
    c = content(lang)
    for f in pl["followups"]:
        f["text"] = c["fu"].get(f["id"]) or f["text"]
        f["option_labels"] = {x: o["fu_options"].get(x) or c.get("fu_opts", {}).get(x) or x for x in f["options"]}
    pl["content_lang"] = content_lang(lang)
    pl["content_coverage"] = content_coverage(lang)
    if a.get("scale"):                                  # risk1: answers named after who owns the risk
        pl["scale"] = [{"v": i, "label": x[0], "hint": x[1]} for i, x in enumerate(a["scale"])]
    return pl


def result(lang: str, res: dict) -> dict:
    """Localised copy of a suite result: names, levels, phases. Ids, numbers and order are untouched."""
    r = copy.deepcopy(res)
    a, b = _a(lang, r["assessment"]), bundle(lang)
    dn = lambda i, fb: a.get("dims", {}).get(i, fb)  # noqa: E731
    lv = a.get("levels")
    r["assessment_title"] = a.get("title", r["assessment_title"])
    if lv:
        r["level"]["name"], r["level"]["description"] = lv[r["level"]["idx"]]
        r["levels"] = [{"floor": x["floor"], "name": lv[i][0], "description": lv[i][1]} for i, x in enumerate(r["levels"])]
    for d in r["dimensions"]:
        d["name"] = dn(d["id"], d["name"])
        if lv:
            d["level"] = lv[d["level_idx"]][0]
    for coll in ("findings", "strengths", "recommendations", "quick_wins", "kpis"):
        for x in r.get(coll, []):
            key = "dim_id" if coll == "kpis" else "dimension"
            if coll == "kpis":
                x["dimension"] = dn(x[key], x["dimension"])
            else:
                x["dimension_name"] = dn(x[key], x["dimension_name"])
    for p in r["roadmap"]:
        name, window = b["phases"][str(p["n"])]
        p["name"], p["window"] = name, window
        for it in p["items"]:
            it["dimension_name"] = dn(it["dimension"], it["dimension_name"])
    band = (r.get("profile") or {}).get("size_band")
    for coll in ("findings", "strengths"):
        for x in r.get(coll, []):
            x["question"] = q_text(lang, x["qid"], band, x["question"])
    for h in r.get("hidden", []):
        h["reason_text"] = b["options"]["reasons"].get(h["reason"], h["reason"])
        h["text"] = q_text(lang, h["id"], band, h["text"])
    c = content(lang)
    for f in r.get("followups", []):
        f["text"] = c["fu"].get(f["id"]) or f["text"]
    micro = band == "micro"
    seen = {}
    for coll in ("recommendations", "quick_wins"):
        for x in r.get(coll, []):
            t = c.get("rec", {}).get(x["id"], {})
            from . import assessment
            has_micro = bool(assessment(r["assessment"])["_q"][x["id"]][1]["rec"].get("variants", {}).get("micro"))
            if micro and has_micro:
                x["title"], x["action"] = t.get("micro_title") or x["title"], t.get("micro_action") or x["action"]
            else:
                x["title"], x["action"] = t.get("title") or x["title"], t.get("action") or x["action"]
            seen[x["id"]] = x
    for p in r["roadmap"]:
        for it in p["items"]:
            if it["id"] in seen:
                it["title"], it["action"] = seen[it["id"]]["title"], seen[it["id"]]["action"]
    for k in r.get("risks", []):
        t = c.get("risk", {}).get(k["id"], {})
        k["title"], k["detail"] = t.get("title") or k["title"], t.get("detail") or k["detail"]
    for k in r.get("kpis", []):
        k["kpi"] = c.get("kpi", {}).get(k["dim_id"]) or k["kpi"]
    ind_en = core.bundle("en")["content"]["industries"]
    ind = core.bundle(lang)["content"]["industries"]
    for n in r.get("notes", []):
        if n.get("key") in b.get("notes", {}):
            industry = n.get("industry", "")
            if industry in ind_en and ind_en.index(industry) < len(ind):
                industry = ind[ind_en.index(industry)]
            n["text"] = b["notes"][n["key"]].format(n=n.get("n", ""), industry=industry)
    for st in r.get("standards", []):
        if core.norm(lang) != "en":
            st["name"] = std_short(lang, st["standard"])
        for c in st["controls"]:
            c["title"] = control_title(lang, c["control"], c["title"])
            c["clause"] = clause(lang, c["clause"])
    r["content_lang"] = content_lang(lang)
    r["recs_lang"] = core.norm(lang) if advice_coverage(lang) == 1.0 else "en"
    return r


def report_labels(lang: str) -> dict:
    return bundle(lang)["report"]


def cover(lang: str, aid: str) -> list:
    return _a(lang, aid).get("cover") or _a("en", aid).get("cover")
