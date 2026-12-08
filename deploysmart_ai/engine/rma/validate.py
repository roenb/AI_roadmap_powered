"""Validation of the RMA configuration stores (used before any admin edit is published and in tests)."""
from __future__ import annotations

COND_KEYS = {"all", "any", "not", "always", "field", "answer", "flag", "gap"}
OPS = {"eq", "in", "not_in", "includes", "includes_any", "gte", "lte"}


def _cond_errors(c, where: str) -> list[str]:
    if not isinstance(c, dict) or not (set(c) & COND_KEYS):
        return [f"{where}: not a condition"]
    errs = []
    for k in ("all", "any"):
        if k in c:
            for i, x in enumerate(c[k]):
                errs += _cond_errors(x, f"{where}.{k}[{i}]")
    if "not" in c:
        errs += _cond_errors(c["not"], f"{where}.not")
    if ("field" in c or "answer" in c) and not (set(c) & OPS):
        errs.append(f"{where}: comparison without operator")
    return errs


def question_ids(q: dict) -> set[str]:
    ids = {x["id"] for x in q.get("tier0", [])} | {x["id"] for x in q.get("tier4_profile", [])}
    for grp in ("tier1", "tier3", "tier4"):
        for qs in q.get(grp, {}).values():
            ids |= {x["id"] for x in qs}
    for d in q.get("domains", []):
        ids |= {x["id"] for x in d["questions"]}
    return ids


def has_cycle(edges: dict[str, list[str]]) -> list[str] | None:
    """Returns one cycle (list of nodes) or None. edges: node -> prerequisites."""
    WHITE, GREY, BLACK = 0, 1, 2
    color = {n: WHITE for n in edges}
    stack: list[str] = []

    def visit(n):
        color[n] = GREY; stack.append(n)
        for m in edges.get(n, []):
            if color.get(m, WHITE) == GREY:
                return stack[stack.index(m):] + [m]
            if color.get(m, WHITE) == WHITE:
                color.setdefault(m, WHITE)
                r = visit(m)
                if r:
                    return r
        color[n] = BLACK; stack.pop()
        return None
    for n in list(edges):
        if color[n] == WHITE:
            r = visit(n)
            if r:
                return r
    return None


def validate_store(store: str, doc: dict) -> list[str]:
    from . import rules
    errs: list[str] = []
    if not isinstance(doc, dict) or not str(doc.get("schema", "")).startswith("deploysmart.rma."):
        return [f"{store}: missing or wrong schema"]
    if store == "questions":
        seen = set()
        def chk(x, where):
            if x["id"] in seen:
                errs.append(f"duplicate question id {x['id']}")
            seen.add(x["id"])
            if not str(x.get("text", "")).strip():
                errs.append(f"{where} {x['id']}: empty text")
            if "level5" in x and not 0 < float(x.get("weight", 1)) <= 5:
                errs.append(f"{x['id']}: weight out of range")
        for x in doc.get("tier0", []) + doc.get("tier4_profile", []):
            chk(x, "context")
        for grp in ("tier1", "tier3", "tier4"):
            for sub, qs in doc.get(grp, {}).items():
                for x in qs:
                    chk(x, f"{grp}.{sub}")
        for d in doc.get("domains", []):
            for x in d["questions"]:
                chk(x, f"domain {d['id']}")
        if sorted(doc.get("anchors", {})) != [str(i) for i in range(6)]:
            errs.append("anchors must define levels 0-5")
    elif store == "rules":
        for grp in ("branching", "weights", "phases"):
            for r in doc.get(grp, []):
                errs += _cond_errors(r.get("when"), f"{grp}.{r.get('id')}")
        prios = [r["priority"] for r in doc.get("phases", [])]
        if len(prios) != len(set(prios)):
            errs.append("phase rules need unique priorities (conflicts are resolved by priority order)")
    elif store == "modules":
        qids = question_ids(rules.load("questions"))
        doms = {d["id"] for d in rules.load("questions")["domains"]}
        ids = {m["id"] for m in doc.get("modules", [])}
        price_ids = {p["id"] for p in rules.load("saas_prices")["prices"]}
        for m in doc.get("modules", []):
            for q in m.get("addresses", {}).get("questions", []):
                if q not in qids:
                    errs.append(f"{m['id']}: unknown question {q}")
            for d in m.get("addresses", {}).get("domains", []):
                if d not in doms:
                    errs.append(f"{m['id']}: unknown domain {d}")
            for dep in m.get("dependencies", []):
                if dep not in ids:
                    errs.append(f"{m['id']}: unknown dependency {dep}")
            for r in m.get("replaces", []):
                if r not in price_ids:
                    errs.append(f"{m['id']}: replaces unknown SaaS line {r}")
            for r, sh in (m.get("replace_share") or {}).items():
                if r not in m.get("replaces", []):
                    errs.append(f"{m['id']}: replace_share for {r}, which it does not replace")
                if not isinstance(sh, (int, float)) or not 0 < sh <= 1:
                    errs.append(f"{m['id']}: replace_share for {r} must be in (0, 1]")
            amt = m.get("price", {}).get("amount")
            if amt is not None and (not isinstance(amt, (int, float)) or amt < 0):
                errs.append(f"{m['id']}: price must be a number >= 0 or null")
        smap = doc.get("selfservice_map") or {}
        for kind in ("readiness", "suite"):
            for key, mids in (smap.get(kind) or {}).items():
                for mid in mids:
                    if mid not in ids:
                        errs.append(f"selfservice_map.{kind}.{key}: unknown module {mid}")
        sd = doc.get("savings_defaults") or {}
        if sd and not (0 < float(sd.get("knowledge_share", 0.7)) <= 1 and int(sd.get("amortise_months", 36)) >= 1):
            errs.append("savings_defaults: knowledge_share must be in (0, 1] and amortise_months >= 1")
        cyc = has_cycle({m["id"]: m.get("dependencies", []) for m in doc.get("modules", [])})
        if cyc:
            errs.append("module dependency cycle: " + " -> ".join(cyc))
    elif store == "saas_prices":
        for p in doc.get("prices", []):
            if not p.get("source", "").startswith("http") or not p.get("checked"):
                errs.append(f"{p.get('id')}: every price needs a source URL and a checked date")
            if not isinstance(p.get("amount"), (int, float)) or p["amount"] < 0:
                errs.append(f"{p.get('id')}: amount must be a number >= 0")
    elif store == "benchmarks":
        for b in doc.get("published", []):
            if not b.get("source") or not b.get("date"):
                errs.append(f"benchmark {b.get('id')}: source and date required")
            if not isinstance(b.get("n"), int) or b["n"] < max(5, int(doc.get("min_cell_size", 5))):
                errs.append(f"benchmark {b.get('id')}: n (respondents behind the figure) of at least {max(5, int(doc.get('min_cell_size', 5)))} required")
        if int(doc.get("min_cell_size", 5)) < 5:
            errs.append("min_cell_size below 5 would expose small groups")
    elif store == "obligations":
        for o in doc.get("items", []):
            if not o.get("domains"):
                errs.append(f"{o.get('id')}: obligation without domains")
    return errs


def validate_all() -> list[str]:
    from . import rules
    errs = []
    for s in rules.STORES:
        errs += validate_store(s, rules.load(s))
    return errs
