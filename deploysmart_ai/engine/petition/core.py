"""Content, validation and the letter composer. Deterministic: no AI is needed to write a letter.
static/petition.js holds the same composer for the live preview; tests compare the two for every maker, role and language."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "content"
LANGS = ("en", "de", "fr", "es", "vi", "zh", "ar")            # en and de live in content.json, the others in content/i18n/<language>.json
MAX_CONCERNS, MAX_NOTE = 4, 600
EMAIL = re.compile(r"^[^@\s,;<>\"]{1,64}@[A-Za-z0-9.-]{1,250}\.[A-Za-z]{2,24}$")


class Invalid(ValueError):
    pass


@lru_cache
def extra(g: str) -> dict:
    """Everything of one added language: wizard, letter, delivery pack, emails and the information page."""
    return json.loads((DATA / "i18n" / f"{g}.json").read_text(encoding="utf-8"))


@lru_cache
def content() -> dict:
    """All texts of all languages in one structure: {"en": ..., "de": ..., "fr": ...} wherever a text stands."""
    c, site = (json.loads((DATA / n).read_text(encoding="utf-8")) for n in ("content.json", "site.json"))
    for k in ("about", "scene", "home"):
        c[k] = {g: site[g][k] for g in site}
    for g in LANGS[2:]:
        x = extra(g)
        c["ui"][g] = {**{k: v for k, v in c["ui"]["en"].items() if k.startswith("ai_")}, **x["ui"]}      # the AI helper only understands English and German
        c["letter"][g] = x["letter"]
        for k in ("about", "scene", "home"):
            c[k][g] = x[k]
        for k, v in x["categories"].items():
            c["categories"][k][g] = v
        for s in c["segments"]:
            s[g] = x["segments"][s["id"]]
        for r in c["roles"]:
            r[g], r["open"][g] = x["roles"][r["id"]]
        for p in c["concerns"]:
            p[g], p["ask"][g] = x["concerns"][p["id"]]
            done = {}
            for cat, w in p.get("for", {}).items():                      # kinds of company that share one wording need it only once
                t = x["concerns"].get(f"{p['id']}@{cat}") or done[w["en"]]
                done[w["en"]] = w[g], w["ask"][g] = t
    return c


def only(x, g: str):
    """The same structure with English and one more language, so a visitor doesn't download seven."""
    if isinstance(x, dict):
        drop = {k for k in LANGS if k not in ("en", g)} if "en" in x else ()
        return {k: only(v, g) for k, v in x.items() if k not in drop}
    return [only(v, g) for v in x] if isinstance(x, (list, tuple)) else x


def lang_for(country: str) -> str:
    """The language a company is written to, by the country it is based in."""
    by = {"de": "DE AT CH", "fr": "FR", "es": "ES MX AR CL CO PE", "vi": "VN", "zh": "CN", "ar": "AE BH EG JO KW MA OM QA SA TN"}
    return next((g for g, cc in by.items() if country in cc.split()), "en")


@lru_cache
def base_oems() -> tuple:
    return tuple(json.loads((DATA / "oems.json").read_text(encoding="utf-8"))["items"])


def lang(v) -> str:
    v = str(v or "en")[:2].lower()
    return v if v in LANGS else "en"


def clean(v, n: int, multiline: bool = False) -> str:
    """Printable text only, trimmed. Control and bidi-override characters never reach a letter, a mail header or a PDF."""
    v = unicodedata.normalize("NFC", str(v or "")).replace("\r\n", "\n")
    if not multiline:
        v = re.sub(r"\s", " ", v)
    v = "".join(c for c in v if (c == "\n" and multiline) or unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Co", "Cn"))
    v = re.sub(r"[ \t]+", " ", v) if multiline else re.sub(r"\s+", " ", v)
    return re.sub(r"\n{3,}", "\n\n", v).strip()[:n].strip()


@lru_cache
def solutions() -> dict:
    s = json.loads((DATA / "solutions.json").read_text(encoding="utf-8"))
    for g in LANGS[2:]:
        x = extra(g)
        for c in s["columns"]:
            c[g] = x["columns"][c["id"]]
        for i in s["items"]:
            i[g] = x["items"][i["id"]]
            if i["id"] in x["titles"]:
                i["title"][g] = x["titles"][i["id"]]
    return s


@lru_cache
def countries() -> dict:
    return json.loads((DATA / "countries.json").read_text(encoding="utf-8"))


def parse_choice(d: dict) -> dict:
    """The answers of the wizard, reduced to known ids and clean text. Suggested solutions are always optional."""
    c = content()
    role = str(d.get("role") or "")
    if role not in {r["id"] for r in c["roles"]}:
        raise Invalid("choose what describes you")
    ids = lambda k: d[k] if isinstance(d.get(k), list) else []                                    # noqa: E731
    concerns = [x["id"] for x in c["concerns"] if x["id"] in ids("concerns")]
    if not 1 <= len(concerns) <= MAX_CONCERNS:
        raise Invalid(f"choose one to {MAX_CONCERNS} points")
    cc = str(d.get("country") or "").upper()
    if cc and cc not in countries():
        raise Invalid("choose a country from the list")
    return {"role": role, "concerns": concerns, "suggest": [x["id"] for x in solutions()["items"] if x["id"] in ids("suggest") and x.get("suggest", True)],
            "other": clean(d.get("other"), 60), "note": clean(d.get("note"), MAX_NOTE, True), "lang": lang(d.get("lang")),
            "name": clean(d.get("name"), 80), "place": clean(d.get("place"), 60), "country": cc}


def say(t: dict, key: str, oem: dict):
    """A text of the letter, in the version for this kind of company where one exists."""
    return t["for"].get(oem["category"], {}).get(key, t[key])


def wording(concern: dict, oem: dict) -> dict:
    return concern.get("for", {}).get(oem["category"], concern)


def subject(oem: dict, g: str) -> str:
    return say(content()["letter"][g], "subject", oem).replace("{brand}", oem["brand"])


def _head(oem: dict, g: str) -> tuple[dict, str]:
    t = content()["letter"][g]
    return t, t["why"].get(oem["category"], t["why"]["default"])


def _demand(t: dict, oem: dict) -> list[str]:
    return ["\n".join([say(t, "proposal", oem), *(f"- {p}" for p in say(t, "pillars", oem))]), "\n".join([t["asks_title"], *(f"{i}. {a}" for i, a in enumerate(say(t, "asks", oem), 1))])]


def compose(oem: dict, ch: dict) -> dict:
    """{"subject", "body"} for one maker and one person's choices."""
    c, g, brand = content(), ch["lang"], oem["brand"]
    t, why = _head(oem, g)
    role = next(r for r in c["roles"] if r["id"] == ch["role"])
    points = [f"- {wording(x, oem)['ask'][g]}" for x in c["concerns"] if x["id"] in ch["concerns"]]
    parts = [t["salutation"].replace("{brand}", brand), f"{role['open'][g]}{t.get('sp', ' ')}{why}", "\n".join([t["matters"], *points]), *_demand(t, oem)]
    names = [x["name"] for x in solutions()["items"] if x["id"] in ch["suggest"]] + ([ch["other"]] if ch["other"] else [])
    if names:
        parts.append(t["suggest"].replace("{list}", t.get("sep", ", ").join(names)))
    if "iaiso" in ch["suggest"]:                                 # whoever recommends IAIso also passes on its real status
        gap = t["gap_for"].get(oem["id"]) or t["gap_cat"].get(oem["category"]) or t["gap"].replace("{thing}", t["thing"].get(oem["category"], t["thing"]["default"]))
        parts.append(t.get("sp", " ").join((t["iaiso"], gap, t["links"])))
    if ch["note"]:
        parts.append(f"{t['note_title']}\n{ch['note']}")
    who = ", ".join(x for x in (ch["place"], countries()[ch["country"]][g] if ch["country"] else "") if x)
    parts += [t["close"], "\n".join(x for x in (t["sign"], ch["name"], who) if x)]
    return {"subject": subject(oem, g), "body": "\n\n".join(parts)}


def petition_text(oem: dict, g: str) -> dict:
    """The common text every signature for this maker stands under: the letter without personal choices. It names no product."""
    t, why = _head(oem, g)
    body = "\n\n".join([why, *_demand(t, oem)])
    return {"body": body, "sha256": hashlib.sha256(body.encode()).hexdigest()}
