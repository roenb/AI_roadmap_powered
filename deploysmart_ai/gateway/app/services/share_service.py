# gateway/app/services/share_service.py
import uuid
import hashlib
import json
from datetime import datetime  # currently unused, but fine to keep if you plan to extend
from redis.asyncio import Redis


async def create_share(
    rdb: Redis,
    report: dict,
    password: str | None = None,
) -> dict:
    """
    Core implementation: create a share record in Redis and return its ID + URL.
    """
    sid = str(uuid.uuid4())[:12]
    key = f"share:{sid}"
    rec = {
        "report": report,
        "password": hashlib.sha256(password.encode()).hexdigest() if password else None,
        "views": 0,
    }
    await rdb.set(key, json.dumps(rec))
    return {
        "id": sid,
        "url": f"https://smarttasks.cloud/share/{sid}",
    }


async def get_share(
    rdb: Redis,
    sid: str,
    pwd: str | None = None,
) -> dict | None:
    """
    Core implementation: fetch a shared report, enforcing password if set.
    """
    raw = await rdb.get(f"share:{sid}")
    if not raw:
        return None

    data = json.loads(raw)

    # If password protected, verify
    if data.get("password") and hashlib.sha256((pwd or "").encode()).hexdigest() != data["password"]:
        return {"error": "wrong_password"}

    data["views"] += 1
    await rdb.set(f"share:{sid}", json.dumps(data))
    return data["report"]


# ─────────────────────────────────────────────
# Backwards-compatible aliases for routes/share.py
# ─────────────────────────────────────────────

async def create_permanent_share(
    rdb: Redis,
    report: dict,
    password: str | None = None,
) -> dict:
    """
    Compatibility wrapper for older code that expects `create_permanent_share`.
    Delegates to `create_share`.
    """
    return await create_share(rdb, report, password)


async def get_shared_report(
    rdb: Redis,
    share_id: str,
    password: str | None = None,
) -> dict | None:
    """
    Compatibility wrapper for older code that expects `get_shared_report`.
    Delegates to `get_share`.
    """
    return await get_share(rdb, share_id, password)