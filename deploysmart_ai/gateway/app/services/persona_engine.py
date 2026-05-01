async def infer_persona(user_context: dict):
    score = user_context.get("readiness_score", 0)

    if score < 40:
        return "WHY_SEEKER"
    if score < 70:
        return "HOW_BUILDER"
    return "OPERATOR"