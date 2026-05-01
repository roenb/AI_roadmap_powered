from gateway.app.services.attribution_weights import weighted_attribution


def map_revenue(amount: float, touches: list):
    weighted = weighted_attribution(touches)
    return [
        {"event": t[0]["event"], "revenue": round(amount * t[1], 2)}
        for t in weighted
    ]
