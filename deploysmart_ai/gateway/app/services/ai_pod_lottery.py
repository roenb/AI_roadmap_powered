import random

INVITE_CODE_MULTIPLIER = 1.5
PREMIUM_MULTIPLIER = 2.0


def calculate_ai_pod_allocation(user):
    base = 1.0

    if user.subscription == "PREMIUM":
        base *= PREMIUM_MULTIPLIER

    if user.invite_code_used:
        base *= INVITE_CODE_MULTIPLIER

    lottery_factor = random.uniform(0.85, 1.15)
    return min(base * lottery_factor, 3.0)