def assign_experiment(persona: dict):
    confidence = persona.get("confidence", 0.5)

    if confidence > 0.7:
        return "HIGH_CONFIDENCE_A"
    if confidence < 0.4:
        return "LOW_CONFIDENCE_B"
    return "CONTROL"
