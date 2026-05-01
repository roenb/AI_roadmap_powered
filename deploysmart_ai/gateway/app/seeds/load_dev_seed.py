import json
from pathlib import Path

SEED_PATH = Path(__file__).parent / "dev_seed.json"

def load_dev_seed():
    if not SEED_PATH.exists():
        return {}

    with open(SEED_PATH, "r") as f:
        return json.load(f)
