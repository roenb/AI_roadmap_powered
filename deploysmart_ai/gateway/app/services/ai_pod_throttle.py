def allowed_ai_usage(confidence: float, churn_risk: float, ltv: float):
    if churn_risk > 0.75:
        return 0.2
    if confidence < 0.4:
        return 0.3
    if ltv > 500:
        return 1.0
    return 0.6
