from datetime import datetime, timedelta

COHORT_EVENTS = []


def record_cohort_event(user_id: str, cohort: str, event: str):
    COHORT_EVENTS.append({
        "user_id": user_id,
        "cohort": cohort,
        "event": event,
        "timestamp": datetime.utcnow()
    })


def decay_curve(cohort: str, days: int = 30):
    now = datetime.utcnow()
    curve = {}

    for day in range(days):
        cutoff = now - timedelta(days=day)
        curve[day] = sum(
            1 for e in COHORT_EVENTS
            if e["cohort"] == cohort and e["timestamp"] >= cutoff
        )

    return curve
