def calculate_allowance(confidence: float, churn_risk: float):
    if churn_risk > 0.75:
        return {"level": 0.2, "reason": "HIGH_CHURN_RISK"}
    if confidence < 0.4:
        return {"level": 0.3, "reason": "LOW_CONFIDENCE"}
    return {"level": 1.0, "reason": "FULL_ACCESS"}
