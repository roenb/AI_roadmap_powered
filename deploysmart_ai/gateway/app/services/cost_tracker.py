PIPELINE_COSTS = []

COST_PER_1K_TOKENS = 0.002


def record_cost(user_id, pipeline, tokens_used):
    cost = (tokens_used / 1000) * COST_PER_1K_TOKENS
    PIPELINE_COSTS.append({
        "user_id": user_id,
        "pipeline": pipeline,
        "tokens": tokens_used,
        "cost": round(cost, 6)
    })
    return cost


def get_costs():
    return PIPELINE_COSTS