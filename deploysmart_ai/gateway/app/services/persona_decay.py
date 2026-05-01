from datetime import datetime, timedelta

PERSONA_EVENTS = []


def record_persona_event(user_id: str, confidence: float):
    PERSONA_EVENTS.append({
        "user_id": user_id,
        "confidence": confidence,
        "timestamp": datetime.utcnow()
    })


def detect_decay(user_id: str, days: int = 14):
    cutoff = datetime.utcnow() - timedelta(days=days)
    events = [e for e in PERSONA_EVENTS if e["user_id"] == user_id and e["timestamp"] >= cutoff]

    if len(events) < 2:
        return False

    return events[-1]["confidence"] < events[0]["confidence"] * 0.75
