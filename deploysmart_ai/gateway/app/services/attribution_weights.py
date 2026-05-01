from math import exp


def weighted_attribution(touches: list, model: str = "time_decay"):
    if not touches:
        return []

    if model == "first_touch":
        return [(touches[0], 1.0)]

    if model == "last_touch":
        return [(touches[-1], 1.0)]

    # time-decay default
    weights = []
    total = 0.0

    for i, t in enumerate(touches[::-1]):
        w = exp(-0.5 * i)
        total += w
        weights.append((t, w))

    return [(t, round(w / total, 4)) for t, w in weights]
