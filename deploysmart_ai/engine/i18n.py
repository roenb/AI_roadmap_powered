"""Translations for the whole customer journey: website, questionnaire, live progress, results, PDF and email.

engine/i18n/en.json is the source of truth. Other languages override keys; anything missing falls back to
English, so a partial translation can never break a page or a report. Run `python -m engine.i18n` to see
coverage per language.
"""
from __future__ import annotations

import copy
import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path

DIR = Path(__file__).resolve().parent / "i18n"
SUPPORTED = ["en", "de", "fr", "es", "vi", "zh", "ar"]
RTL = {"ar"}


def norm(lang: str | None) -> str:
    code = (lang or "en").strip().lower().replace("_", "-").split("-")[0]
    return code if code in SUPPORTED else "en"


def _merge(base, over):
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = _merge(base.get(k), v) if k in base else v
        return out
    if isinstance(base, list) and isinstance(over, list) and len(base) == len(over):
        return [_merge(b, o) for b, o in zip(base, over)]
    return over if over not in (None, "") else base


@lru_cache(maxsize=None)
def bundle(lang: str) -> dict:
    lang = norm(lang)
    en = json.loads((DIR / "en.json").read_text(encoding="utf-8"))
    if lang == "en":
        return en
    p = DIR / f"{lang}.json"
    if not p.is_file():
        return en
    return _merge(en, json.loads(p.read_text(encoding="utf-8")))


def tr(lang: str, key: str, **kw) -> str:
    node = bundle(lang)
    for part in key.split("."):
        node = node.get(part) if isinstance(node, dict) else None
        if node is None:
            return key
    s = str(node)
    if kw:
        try:
            s = s.format(**kw)
        except (KeyError, IndexError, ValueError):
            pass
    return s


def languages() -> list[dict]:
    return [{"code": c, "name": bundle(c)["meta"]["name"], "dir": bundle(c)["meta"]["dir"]} for c in SUPPORTED]


def fmt_dt(lang: str, dt: datetime, short: bool = False) -> str:
    pat = bundle(lang)["meta"]["short_date" if short else "date_fmt"]
    if norm(lang) == "en":
        return dt.strftime(pat)
    return dt.strftime(pat)          # non-English patterns are numeric, so no locale-dependent names


# ------------------------------------------------------------------------------------- content localisation
def questionnaire(lang: str, base: dict) -> dict:
    b = bundle(lang)["content"]
    q = copy.deepcopy(base)
    for d in q["dimensions"]:
        d.update({k: v for k, v in b["dims"].get(d["id"], {}).items() if v})
        for qq in d["questions"]:
            qq["text"] = b["q"].get(qq["id"], {}).get("text") or qq["text"]
    for i, s in enumerate(q["scale"]):
        s.update(b["scale"][i])
    q["industry_labels"] = b["industries"]          # values stay canonical (English); labels are localised
    for p in q["phases"]:
        p.update(b["phases"][str(p["n"])])
    for i, lv in enumerate(q["levels"]):
        lv.update(b["levels"][i])
    return q


def result(lang: str, res: dict) -> dict:
    """Localised copy of a scoring result. Ids, numbers and order are untouched."""
    if norm(lang) == "en":
        r = copy.deepcopy(res)
        for n in r.get("notes", []):
            if isinstance(n, dict):
                n["text"] = n.get("text", "")
        return r
    b = bundle(lang)["content"]
    r = copy.deepcopy(res)
    dn = lambda i, fb: b["dims"].get(i, {}).get("name") or fb  # noqa: E731
    lv = b["levels"]
    r["level"]["name"] = lv[r["level"].get("idx", 0)]["name"]
    r["level"]["description"] = lv[r["level"].get("idx", 0)]["description"]
    for d in r["dimensions"]:
        d["name"] = dn(d["id"], d["name"])
        d["level"] = lv[d.get("level_idx", 0)]["name"]
    for f in r["findings"] + r["strengths"]:
        f["dimension_name"] = dn(f["dimension"], f["dimension_name"])
        f["question"] = b["q"].get(f.get("qid", ""), {}).get("text") or f["question"]
    seen = {}
    for rec in r["recommendations"]:
        rec["dimension_name"] = dn(rec["dimension"], rec["dimension_name"])
        qb = b["q"].get(rec["id"], {})
        rec["title"] = qb.get("rec_title") or rec["title"]
        rec["action"] = qb.get("rec_action") or rec["action"]
        if rec.get("deferred"):
            rec["deferred_reason"] = b.get("rec_deferred") or rec.get("deferred_reason")
        if rec.get("note_key"):
            rec["note"] = b.get(rec["note_key"]) or rec.get("note")
        seen[rec["id"]] = rec
    for qw in r["quick_wins"]:
        qw.update({k: seen[qw["id"]][k] for k in ("title", "action", "dimension_name", "deferred_reason", "note")
                   if qw["id"] in seen and k in seen[qw["id"]]})
    for p in r["roadmap"]:
        p.update(b["phases"][str(p["n"])])
        for it in p["items"]:
            if it["id"] in seen:
                it.update({k: v for k, v in seen[it["id"]].items() if k in ("title", "action", "dimension_name",
                                                                               "deferred_reason", "note")})
    for k in r["risks"]:
        k.update(b["risks"].get(k.get("id", ""), {}))
    for k in r["kpis"]:
        k["dimension"] = dn(k.get("dim_id", ""), k["dimension"])
        k["kpi"] = b["kpis"].get(k.get("dim_id", ""), k["kpi"])
    ind = bundle("en")["content"]["industries"]
    for n in r.get("notes", []):
        if isinstance(n, dict) and n.get("key") in b["notes"]:
            industry = n.get("industry", "")
            if industry in ind:
                industry = b["industries"][ind.index(industry)]
            n["text"] = b["notes"][n["key"]].format(n=n.get("n", ""), industry=industry)
    return r


def council_name(lang: str, name: str) -> str:
    return bundle(lang)["content"].get("council", {}).get(name) or name


def coverage() -> dict:
    en = bundle("en")

    def keys(o, p=""):
        if isinstance(o, dict):
            for k, v in o.items():
                yield from keys(v, f"{p}.{k}" if p else k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                yield from keys(v, f"{p}[{i}]")
        else:
            yield p

    all_keys = set(keys(en))
    out = {}
    for lang in SUPPORTED[1:]:
        p = DIR / f"{lang}.json"
        own = set(keys(json.loads(p.read_text(encoding="utf-8")))) if p.is_file() else set()
        out[lang] = {"translated": len(own & all_keys), "total": len(all_keys), "missing": sorted(all_keys - own)[:15]}
    return out


if __name__ == "__main__":
    for k, v in coverage().items():
        print(f"{k}: {v['translated']}/{v['total']}" + (f"  missing e.g. {v['missing'][:5]}" if v["missing"] else ""))
