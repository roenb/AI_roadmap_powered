"""Industry comparison (design note v1.4.0 section 3, arbitration R7 'benchmarks').

Sources, in order: (a) DeploySmart's own anonymised aggregate, only for cells with at least min_cell_size completed
assessments (k-anonymity); (b) figures published by admin with a citation and date; (c) nothing - the report says
there is no benchmark yet instead of inventing one.
"""
from __future__ import annotations

from statistics import median

from . import rules as R


def own_aggregate(records: list, sector: str, size: str, key) -> dict | None:
    """records: completed assessments as dicts with 'sector', 'size' and values read by key(record) -> {dim: score}."""
    k = int(R.load("benchmarks").get("min_cell_size", 5))
    cell = [r for r in records if r.get("sector") == sector and r.get("size") == size]
    if len(cell) < max(5, k):
        return None
    dims: dict[str, list] = {}
    for r in cell:
        for d, v in (key(r) or {}).items():
            if v is not None:
                dims.setdefault(d, []).append(float(v))
    out = {d: round(median(vs), 1) for d, vs in dims.items() if len(vs) >= max(5, k)}
    return {"source": "DeploySmart anonymised aggregate", "n": len(cell), "values": out, "method": "median"} if out else None


def published(sector: str, size: str) -> dict | None:
    for b in R.load("benchmarks").get("published", []):
        if b.get("sector") == sector and b.get("size") in (size, "all") and b.get("source") and b.get("date"):
            return {"source": b["source"], "date": b["date"], "values": b.get("values", {}), "n": b.get("n"),
                    "method": b.get("method", "published")}
    return None


def compare(scores: dict, sector: str, size: str, records: list | None = None, key=None) -> dict:
    bench = (own_aggregate(records or [], sector, size, key) if key else None) or published(sector, size)
    if not bench:
        return {"available": False, "sector": sector, "size": size,
                "message": "No benchmark for this sector and size yet - we do not estimate one."}
    rows = []
    for d, v in scores.items():
        b = bench["values"].get(d)
        rows.append({"dimension": d, "score": v, "benchmark": b,
                     "delta": None if (b is None or v is None) else round(v - b, 1)})
    return {"available": True, "sector": sector, "size": size, **{k: bench[k] for k in bench if k != "values"}, "rows": rows}
