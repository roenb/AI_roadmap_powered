"""RMA configuration stores and the condition language used by branching, weight, target, phase, shadow-AI and
validation rules (engine/rma/data/*.json). Deterministic and side-effect free.

Condition forms:
  {"all": [c, ...]}  {"any": [c, ...]}  {"not": c}  {"always": true}
  {"field": "0.6", "eq"|"in"|"not_in"|"includes"|"includes_any"|"gte"|"lte": value}   - Tier 0 profile fields
  {"answer": "4.7", "lte"|"gte"|"eq": n}                                             - maturity answers (0-5)
  {"flag": "shadow_ai"}                                                               - computed flags
  {"gap": "current_lte"|"gap_gte"|"domain_weight_gte"|"question_in"|"tier", "value": v} - gap context
"""
from __future__ import annotations

import copy
import json
import threading
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).with_name("data")
STORES = ("questions", "rules", "obligations", "templates", "modules", "saas_prices", "benchmarks")
_override_dir: Path | None = None          # admin edits live in <data_dir>/rma_config/<store>.json (versioned)
_lock = threading.Lock()


def set_override_dir(p: Path | None) -> None:
    global _override_dir
    _override_dir = Path(p) if p else None
    _load.cache_clear()


def load(store: str) -> dict:
    """A private deep copy: callers may change it without touching the cache (R8 lock rules-immutable)."""
    return copy.deepcopy(_load(store))


@lru_cache(maxsize=None)
def _load(store: str) -> dict:
    if store not in STORES:
        raise KeyError(store)
    if _override_dir and (_override_dir / f"{store}.json").is_file():
        return json.loads((_override_dir / f"{store}.json").read_text(encoding="utf-8"))
    return json.loads((DATA / f"{store}.json").read_text(encoding="utf-8"))


def save(store: str, doc: dict, actor: str) -> dict:
    """Admin edit: validates, stamps a new version, keeps the previous one (history/) and clears caches."""
    from .validate import validate_store
    if store not in STORES:
        raise KeyError(store)
    errs = validate_store(store, doc)
    if errs:
        raise ValueError("; ".join(errs[:10]))
    if not _override_dir:
        raise RuntimeError("no config directory")
    with _lock:
        _override_dir.mkdir(parents=True, exist_ok=True)
        hist = _override_dir / "history"; hist.mkdir(exist_ok=True)
        cur = load(store)
        n = len(list(hist.glob(f"{store}.*.json"))) + 1
        (hist / f"{store}.{n:04d}.json").write_text(json.dumps(cur, indent=1, ensure_ascii=False), encoding="utf-8")
        doc = copy.deepcopy(doc)
        base = str(cur.get("version", "0")).split("+")[0]
        doc["version"] = f"{base}+admin.{n}"
        doc["_edited_by"] = actor
        (_override_dir / f"{store}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
        _load.cache_clear()
    return doc


def versions() -> dict:
    return {s: load(s).get("version") for s in STORES}


# ------------------------------------------------------------------ condition evaluation
def _as_list(v):
    return v if isinstance(v, list) else ([] if v in (None, "") else [v])


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _cmp(actual, cond: dict) -> bool:
    if "eq" in cond:
        return actual == cond["eq"]
    if "in" in cond:
        return actual in cond["in"]
    if "not_in" in cond:
        return actual not in cond["not_in"] and actual not in (None, "")
    if "includes" in cond:
        return cond["includes"] in _as_list(actual)
    if "includes_any" in cond:
        return bool(set(_as_list(actual)) & set(cond["includes_any"]))
    n = _num(actual)
    if "gte" in cond:
        return n is not None and n >= cond["gte"]
    if "lte" in cond:
        return n is not None and n <= cond["lte"]
    return False


def evaluate(cond: dict | None, ctx: dict) -> bool:
    """ctx: {"profile": {...}, "answers": {qid: level|None}, "flags": set(), "gap": {...} or None}"""
    if not cond:
        return False
    if cond.get("always"):
        return True
    if "all" in cond:
        return all(evaluate(c, ctx) for c in cond["all"])
    if "any" in cond:
        return any(evaluate(c, ctx) for c in cond["any"])
    if "not" in cond:
        return not evaluate(cond["not"], ctx)
    if "field" in cond:
        return _cmp((ctx.get("profile") or {}).get(cond["field"]), cond)
    if "answer" in cond:
        return _cmp((ctx.get("answers") or {}).get(cond["answer"]), cond)
    if "flag" in cond:
        return cond["flag"] in (ctx.get("flags") or set())
    if "gap" in cond:
        g = ctx.get("gap") or {}
        k, v = cond["gap"], cond.get("value")
        if k == "current_lte":
            return g.get("current") is not None and g["current"] <= v
        if k == "gap_gte":
            return g.get("gap", 0) >= v
        if k == "domain_weight_gte":
            return g.get("domain_weight", 1.0) >= v
        if k == "question_in":
            return g.get("question") in v
        if k == "tier":
            return g.get("tier") == v
    return False
