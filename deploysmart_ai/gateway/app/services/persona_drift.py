from datetime import datetime

PERSONA_HISTORY = {}


def record_persona(user_id: str, persona: dict):
    PERSONA_HISTORY.setdefault(user_id, []).append({
        "persona": persona,
        "timestamp": datetime.utcnow().isoformat()
    })


def detect_drift(user_id: str):
    history = PERSONA_HISTORY.get(user_id, [])
    if len(history) < 2:
        return None

    prev = history[-2]["persona"]
    curr = history[-1]["persona"]

    if prev.get("persona") != curr.get("persona"):
        return {
            "from": prev,
            "to": curr,
            "detected_at": datetime.utcnow().isoformat()
        }

    return None
