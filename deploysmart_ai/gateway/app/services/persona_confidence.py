def compute_confidence(persona: dict, drift: dict | None):
    base = persona.get("signal_strength", 0.6)

    if drift:
        base *= 0.75

    return round(min(base, 1.0), 2)
