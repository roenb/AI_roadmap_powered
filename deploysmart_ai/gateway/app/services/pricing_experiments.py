EXPERIMENTS = {
    "HIGH_CONFIDENCE": {"A": 1.0, "B": 1.2},
    "LOW_CONFIDENCE": {"A": 0.8, "B": 1.0}
}


def experimental_price(base_price: float, persona: dict, variant: str = "A"):
    bucket = "HIGH_CONFIDENCE" if persona.get("confidence", 0.5) > 0.7 else "LOW_CONFIDENCE"
    multiplier = EXPERIMENTS.get(bucket, {}).get(variant, 1.0)
    return round(base_price * multiplier, 2)
