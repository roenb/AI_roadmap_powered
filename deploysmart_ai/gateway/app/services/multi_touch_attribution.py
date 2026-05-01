from datetime import datetime

ATTRIBUTION_TOUCHES = {}


def record_touch(attribution_id: str, event_type: str, metadata: dict = None):
    ATTRIBUTION_TOUCHES.setdefault(attribution_id, []).append({
        "event": event_type,
        "metadata": metadata or {},
        "timestamp": datetime.utcnow().isoformat()
    })


def get_touches(attribution_id: str):
    return ATTRIBUTION_TOUCHES.get(attribution_id, [])
