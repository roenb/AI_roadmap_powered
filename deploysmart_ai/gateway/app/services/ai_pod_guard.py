from app.services.ai_pod_throttle import allowed_ai_usage


def enforce_ai_pod_quota(user):
    allowance = allowed_ai_usage(
        user.persona.get("confidence", 0.5),
        user.churn_risk,
        user.ltv
    )

    if allowance < 0.25:
        user.subscription = "LIMITED"
        raise Exception("AI pod throttled due to risk profile")
