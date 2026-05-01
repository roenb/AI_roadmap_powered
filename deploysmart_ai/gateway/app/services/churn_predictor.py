def predict_churn(persona: dict, cohort_decay: dict, attribution_count: int):
    risk = 0.0

    if persona.get("confidence", 0.5) < 0.45:
        risk += 0.4

    if min(cohort_decay.values()) < max(cohort_decay.values()) * 0.5:
        risk += 0.4

    if attribution_count <= 1:
        risk += 0.2

    return round(min(risk, 1.0), 2)
