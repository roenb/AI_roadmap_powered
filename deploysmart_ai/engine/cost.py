"""Per-report model cost through sf-smartllmcost (local GPU amortised vs cloud per-token)."""
from __future__ import annotations

from sf_smartllmcost.pricing import amortized_gpu_hour, self_hosted_cost, token_cost

from .config import Settings


def estimate(s: Settings, route: str, usage: dict, model: str = "") -> dict:
    pin = int(usage.get("prompt_tokens") or 0)
    pout = int(usage.get("completion_tokens") or 0)
    out = {"route": route, "model": model, "prompt_tokens": pin, "completion_tokens": pout, "usd": 0.0,
           "basis": "no model calls"}
    if route == "lan":
        hour = amortized_gpu_hour(s.gpu_capex_usd, power_watts=s.gpu_power_watts, power_price_kwh=s.power_price_kwh)
        hourly = float(hour["gpu_hour_usd"] if isinstance(hour, dict) else hour)
        usd = self_hosted_cost(pout, s.gpu_tokens_per_sec, hourly) or 0.0
        out.update(usd=round(usd, 4), basis=(f"self-hosted: GPU capex ${s.gpu_capex_usd:,.0f}/3y, {s.gpu_power_watts:.0f} W, "
                                             f"{s.gpu_tokens_per_sec:.0f} tok/s -> ${hourly:.3f}/GPU-h"))
    elif route == "cloud":
        snap = {"snapshot_date": "configured", "models": {"cloud": {"input": s.cloud_price_in, "output": s.cloud_price_out}}}
        usd = token_cost("cloud", pin, pout, snapshot=snap) or 0.0
        out.update(usd=round(usd, 4), basis=f"cloud list price ${s.cloud_price_in}/M in, ${s.cloud_price_out}/M out (DS_CLOUD_PRICE_*)")
    return out
