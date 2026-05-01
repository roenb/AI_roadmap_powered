import hashlib

EXPERIMENTS = {
    "INVITE_MESSAGING": ["A", "B"],
    "FORECAST_STORY": ["CONTROL", "NARRATIVE"]
}


def assign_variant(user_id: str, experiment: str):
    variants = EXPERIMENTS.get(experiment)
    if not variants:
        return None

    h = hashlib.sha256(f"{user_id}:{experiment}".encode()).hexdigest()
    return variants[int(h, 16) % len(variants)]
