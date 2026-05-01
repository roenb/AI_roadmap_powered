BASE_COST = 1.0


def price_for_persona(persona: dict):
    confidence = persona.get("confidence", 0.5)

    if confidence >= 0.85:
        return round(BASE_COST * 1.5, 2)
    if confidence <= 0.4:
        return round(BASE_COST * 0.6, 2)

    return BASE_COST
