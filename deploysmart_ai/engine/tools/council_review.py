"""Run a governed sprint council over a brief (e.g. the platform readiness findings) on your LAN or cloud model.

    python -m engine.tools.council_review --brief docs/platform_brief.json [--domain security_review] [--route lan]

Uses the engine's model settings (engine/.env): the same LAN backend (gpt-oss safe), IAIso governance and
hash-chained run log as customer reports. Prints the council's merged view per step and verifies the log.
"""
from __future__ import annotations

import argparse
import json
import sys

from sprintcouncil import GovernanceConfig, run_council, verify

from ..config import get_settings
from ..inference import cloud_backend, lan_backend, plan_route


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--brief", required=True, help="JSON brief: title, problem, context, constraints, required_outputs")
    ap.add_argument("--domain", default="security_review", help="sprintcouncil domain (see `sprintcouncil domains`)")
    ap.add_argument("--route", default="", help="lan | cloud (default: engine setting, LAN first)")
    ap.add_argument("--out", default="", help="run directory root (default: DS_DATA_DIR/councils)")
    ap.add_argument("--max-calls", type=int, default=120)
    a = ap.parse_args()
    s = get_settings()
    if a.route:
        s.route = a.route
    plan = plan_route(s, "cloud_ok" if s.route != "lan" else "local_only")
    if plan["route"] == "offline":
        print(f"no model reachable: {plan['reason']}", file=sys.stderr)
        return 2
    backend = lan_backend(s) if plan["route"] == "lan" else cloud_backend(s)
    brief = json.load(open(a.brief, encoding="utf-8"))
    res = run_council(brief, domain=a.domain, backend=backend, out_dir=a.out or str(s.data_dir / "councils"),
                      governance=GovernanceConfig(enabled=True, max_total_calls=a.max_calls),
                      parallel=max(1, s.council_parallel))
    chain = verify(res.run_dir)
    print(f"route {plan['route']} ({plan['reason']}) | quality {res.quality.get('grade')} | "
          f"governance {res.governance.get('engine')} peak {res.governance.get('peak_pressure')} | "
          f"chain ok={chain.get('ok')} events={chain.get('events')}")
    for rnd in res.rounds:
        j = rnd["juror"] if isinstance(rnd, dict) else rnd.juror
        print(f"\n## {rnd['step_title'] if isinstance(rnd, dict) else rnd.step_title}\n{j.get('merge_summary', '')}")
        for n in j.get("next_steps", [])[:5]:
            print(f"  - {n}")
    print(f"\nfull run: {res.run_dir}  (spec.md, transcript.md, report.html, events.jsonl)")
    return 0 if chain.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
