import uuid
from datetime import datetime

ATTRIBUTIONS = {}


def create_attribution(invite_code: str):
    attribution_id = str(uuid.uuid4())
    ATTRIBUTIONS[attribution_id] = {
        "attribution_id": attribution_id,
        "invite_code": invite_code,
        "created_at": datetime.utcnow().isoformat(),
        "events": []
    }
    return ATTRIBUTIONS[attribution_id]


def record_event(attribution_id: str, event: str, payload=None):
    if attribution_id not in ATTRIBUTIONS:
        return
    ATTRIBUTIONS[attribution_id]["events"].append({
        "event": event,
        "payload": payload,
        "timestamp": datetime.utcnow().isoformat()
    })


def get_attribution(attribution_id: str):
    return ATTRIBUTIONS.get(attribution_id)
