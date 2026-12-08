"""SaaS savings estimate (design note v1.4.0 section 4, arbitration R7 'savings').

Rules:
- Only SaaS the customer selected in the tools step or confirmed in the savings step is counted (never assumed).
- Each SaaS line is counted once, even when several modules can replace it.
- The customer's own spend overrides the list price for that line.
- Savings are hidden while any module price needed is a placeholder, or when currencies differ and no rate is set.
- Every price carries its source and the date it was checked; every assumption is returned with the estimate.
"""
from __future__ import annotations

from . import rules as R

DEFAULTS = {"knowledge_share": 0.7, "amortise_months": 36, "sites": 1, "accounts": 1, "day_rate": None, "fx": {}}


def _qty(unit: str, seats: int, sites: int, accounts: int) -> int:
    if unit == "per_user_month":
        return seats
    if unit == "per_site_month":
        return sites
    return accounts


def _money(x):
    return None if x is None else round(float(x) + 1e-9, 2)


def estimate(*, tools: list | None = None, confirmed: list | None = None, spend: dict | None = None,
             employees=None, seats=None, options: dict | None = None, modules: list | None = None,
             prices: list | None = None, spend_currency: str | None = None) -> dict:
    opt = {**DEFAULTS, **(R.load("modules").get("savings_defaults") or {}), **(options or {})}
    modules = modules if modules is not None else R.load("modules")["modules"]
    prices = prices if prices is not None else R.load("saas_prices")["prices"]
    tools, confirmed, spend = set(tools or []), set(confirmed or []), dict(spend or {})
    try:
        emp = int(employees)
    except (TypeError, ValueError):
        emp = 0
    if seats:
        n_seats, seat_rule = int(seats), "seats entered by the customer"
    else:
        n_seats = max(1, round(emp * float(opt["knowledge_share"]))) if emp else 0
        seat_rule = f"employees {emp} x knowledge-worker share {opt['knowledge_share']}"
    sites, accounts = int(opt["sites"]), int(opt["accounts"])
    assumptions = [{"key": "seats", "value": n_seats, "rule": seat_rule},
                   {"key": "sites", "value": sites}, {"key": "accounts", "value": accounts},
                   {"key": "billing", "value": "annual list prices before tax and discounts"},
                   {"key": "amortise_months", "value": opt["amortise_months"]}]
    if not opt.get("day_rate"):
        assumptions.append({"key": "installation", "value": "excluded",
                            "rule": "no installation day rate set in admin - one-off installation is not deducted"})

    by_id = {p["id"]: p for p in prices}
    replacers: dict[str, list] = {}
    for m in modules:
        for pid in m.get("replaces", []):
            replacers.setdefault(pid, []).append(m)

    lines, seen = [], set()
    for p in prices:
        why = None
        if p["id"] in confirmed:
            why = "confirmed by customer"
        elif tools & set(p.get("tool_ids", [])):
            why = "selected in the tools step: " + ", ".join(sorted(tools & set(p["tool_ids"])))
        if not why or p["id"] in seen or p["id"] not in replacers:
            continue
        seen.add(p["id"])
        qty = _qty(p["unit"], n_seats, sites, accounts)
        if p["id"] in spend and spend[p["id"]] not in (None, ""):
            cur, basis = float(spend[p["id"]]), "customer-entered annual spend"
            cur_ccy = spend_currency or opt.get("spend_currency") or p["currency"]
        else:
            cur, basis, cur_ccy = p["amount"] * qty * 12, f"list price {p['amount']} {p['currency']} x {qty} x 12", p["currency"]
        rep = replacers[p["id"]][0]
        share = float((rep.get("replace_share") or {}).get(p["id"], 1.0))
        lines.append({"saas": p["id"], "product": p["product"], "plan": p["plan"], "why": why, "unit": p["unit"],
                      "quantity": qty, "current_annual": _money(cur), "currency": cur_ccy, "basis": basis,
                      "replace_share": share, "replaceable_annual": _money(cur * share),
                      "source": p["source"], "checked": p["checked"],
                      "replaced_by": [m["id"] for m in replacers[p["id"]]]})

    if not lines:
        return {"status": "no_selected_saas", "lines": [], "assumptions": assumptions, "modules": [],
                "message": "No SaaS tool you selected is replaced by a catalogue module, so no saving is claimed."}

    # one module per line: the first replacer (catalogue order) - modules shared across lines are costed once
    chosen = {}
    for ln in lines:
        mid = ln["replaced_by"][0]
        chosen.setdefault(mid, next(m for m in modules if m["id"] == mid))
    pending, mod_rows = [], []
    for mid, m in chosen.items():
        pr = m.get("price") or {}
        if pr.get("amount") is None or pr.get("status") == "placeholder":
            pending.append(mid)
            mod_rows.append({"module": mid, "name": m["name"], "annual": None, "currency": pr.get("currency"), "status": "price to be confirmed"})
            continue
        qty = _qty(pr["unit"], n_seats, sites, accounts)
        annual = pr["amount"] * (1 if pr["unit"] in ("one_off", "per_engagement") else qty * 12)
        install = None
        if opt.get("day_rate") and m.get("install_days"):
            install = float(opt["day_rate"]) * m["install_days"] * 12 / float(opt["amortise_months"])
        mod_rows.append({"module": mid, "name": m["name"], "annual": _money(annual), "install_annualised": _money(install),
                         "currency": pr["currency"], "unit": pr["unit"], "quantity": qty})

    current_total = {}
    for ln in lines:
        current_total[ln["currency"]] = current_total.get(ln["currency"], 0) + ln["current_annual"]
    out = {"lines": lines, "modules": mod_rows, "assumptions": assumptions,
           "current_annual": {k: _money(v) for k, v in current_total.items()}}
    if pending:
        return {**out, "status": "prices_pending", "pending_modules": pending,
                "message": "Savings are not shown until SmartTasks confirms prices for: " + ", ".join(pending)}

    # currency: convert everything to the module currency using admin-set rates, else hide
    target = mod_rows[0]["currency"]
    fx = opt.get("fx") or {}

    def conv(amount, ccy):
        if ccy == target:
            return amount
        rate = fx.get(f"{ccy}->{target}")
        return None if rate is None else amount * float(rate)
    cur_conv = [conv(ln["replaceable_annual"], ln["currency"]) for ln in lines]
    if any(c is None for c in cur_conv) or any(r["currency"] != target for r in mod_rows):
        return {**out, "status": "currency_mismatch",
                "message": f"Prices are in different currencies and no exchange rate to {target} is set in admin."}
    cost = sum(r["annual"] + (r["install_annualised"] or 0) for r in mod_rows)
    current = sum(cur_conv)
    if fx:
        assumptions.append({"key": "fx", "value": fx})
    shares = {ln["saas"]: ln["replace_share"] for ln in lines if ln["replace_share"] < 1}
    if shares:
        assumptions.append({"key": "replace_share", "value": shares,
                            "rule": "only this share of the plan is replaced (e.g. office apps, not email or meetings)"})
    return {**out, "status": "ok", "currency": target, "current_total": _money(sum(conv(l["current_annual"], l["currency"]) for l in lines)),
            "replaceable_total": _money(current), "new_total": _money(cost),
            "annual_saving": _money(current - cost), "three_year_saving": _money((current - cost) * 3),
            "message": "Estimate from public list prices (or your own figures) minus SmartTasks module prices."}
