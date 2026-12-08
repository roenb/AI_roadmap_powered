"""Traceability matrix FS-RMA-001 -> code -> test (R8 lock traceability-gate).

python -I engine/tools/rma_trace.py <FS-RMA-001 spec .md/.txt> [--out matrix.md]
Reads every 'FR-x.y.z <title>' with its 'Priority:' line and the UAT table from the spec, finds the tests that name
the id (test name or comment), and lists Must items without a test. Exit code 1 when a Must FR has no test."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
# FRs whose tests carry a broader marker (one marker covers the group) - kept explicit so the matrix stays honest
GROUPS = {"FR-3.2.1": ["FR-3.2.4", "BR no-AI"], "FR-3.2.2": ["UAT-14", "FR-3.2.3"], "FR-3.2.5": ["UAT-01"],
          "FR-3.3.1": ["UAT-01"], "FR-3.3.2": ["test_compute_is_idempotent", "test_na_is_excluded"],
          "FR-3.4.1": ["UAT-01"], "FR-3.4.2": ["UAT-01", "test_scores_stay_on_0_5"], "FR-3.4.4": ["UAT-02"],
          "FR-3.5.1": ["test_board_aspirational"], "FR-3.5.2": ["UAT-02"],
          "FR-3.6.1": ["UAT-03"], "FR-3.6.2": ["UAT-03"], "FR-3.6.5": ["UAT-03"],
          "FR-3.8.1": ["UAT-15"], "FR-3.8.2": ["UAT-15"], "FR-3.8.3": ["UAT-15"], "FR-3.8.4": ["test_board_aspirational"],
          "FR-3.9.2": ["test_gap_register_severity"], "FR-3.9.3": ["test_gap_register_severity"],
          "FR-3.10.1": ["test_gap_register_severity"], "FR-3.10.2": ["UAT-05"], "FR-3.10.3": ["test_top10_respects_pins"],
          "FR-3.11.1": ["test_gap_register_severity"], "FR-3.11.2": ["test_gap_register_severity"], "FR-3.11.3": ["UAT-06"],
          "FR-3.12.1": ["test_unmapped_gaps"], "FR-3.12.2": ["test_unmapped_gaps"], "FR-3.12.3": ["test_unmapped_gaps"],
          "FR-3.13.4": ["dashboard"], "FR-3.13.5": [], "FR-3.15.1": [], "FR-3.15.2": ["UAT-11"], "FR-3.15.3": ["UAT-11"],
          "FR-3.15.4": ["UAT-11"], "FR-3.16.1": ["test_shipped_config_is_valid"], "FR-3.16.3": ["test_benchmark_needs_five"],
          "FR-3.7.4": ["test_gap_register_severity", "warnings"]}


def spec_items(text: str) -> list[dict]:
    items = []
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        m = re.match(r"^(FR-\d+\.\d+\.\d+)\s+(.*)$", ln.strip())
        if m:
            pri = next((re.sub(r"Priority:\s*", "", x).strip() for x in lines[i + 1:i + 4] if x.strip().startswith("Priority")), "?")
            items.append({"id": m.group(1), "title": m.group(2).strip(), "priority": pri})
        u = re.match(r"^(UAT-\d+)\s+(.*?)\t", ln)
        if u:
            items.append({"id": u.group(1), "title": u.group(2).strip(), "priority": "UAT"})
    return items


def test_index() -> dict[str, list[str]]:
    idx: dict[str, list[str]] = {}
    for f in sorted(TESTS.rglob("*.py")):
        cur = None
        for ln in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*def (test_\w+)", ln)
            if m:
                cur = f"{f.relative_to(ROOT)}::{m.group(1)}"
                name = m.group(1).replace("test_UAT_", "UAT-").split("_")[0] if m.group(1).startswith("test_UAT_") else None
                if name:
                    idx.setdefault(name, []).append(cur)
            if cur:
                for tag in re.findall(r"(FR-\d+\.\d+\.\d+|BR-\d+|UAT-\d+)", ln):
                    idx.setdefault(tag, []).append(cur)
                idx.setdefault(cur.split("::")[1], []).append(cur)
    for k in idx:
        idx[k] = sorted(set(idx[k]))
    return idx


def main(argv: list[str]) -> int:
    spec = Path(argv[1]).read_text(encoding="utf-8")
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else None
    idx = test_index()
    rows, missing = [], []
    for it in spec_items(spec):
        tests = list(idx.get(it["id"], []))
        for g in GROUPS.get(it["id"], []):
            tests += [t for k, v in idx.items() if k.startswith(g) or g in k for t in v]
        tests = sorted(set(tests))
        if not tests and it["priority"] in ("M", "UAT"):
            missing.append(it["id"])
        rows.append(f"| {it['id']} | {it['priority']} | {it['title'][:60]} | {len(tests)} | {', '.join(t.split('::')[1] for t in tests[:3])} |")
    md = ["# FS-RMA-001 traceability: requirement -> test", "", f"Must FRs and UATs without a test: {', '.join(missing) or 'none'}", "",
          "| Item | Priority | Title | Tests | Examples |", "|---|---|---|---|---|"] + rows
    text = "\n".join(md) + "\n"
    if out:
        out.write_text(text, encoding="utf-8")
    else:
        print(text)
    print(f"items {len(rows)}, Must/UAT without test: {len(missing)} {missing}", file=sys.stderr)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
