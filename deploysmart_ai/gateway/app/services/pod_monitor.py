# gateway/app/services/pod_monitor.py
import asyncio
import httpx
import logging
import json
from datetime import datetime, timedelta
from redis.asyncio import Redis
from .alert_service import alert_unhealthy_pod

logger = logging.getLogger(__name__)

UNHEALTHY_THRESHOLD = 300  # 5 minutes
UNHEALTHY_TRACKER = "pod_unhealthy_since"

async def mark_pod_unhealthy(rdb: Redis, session_id: str, error: str):
    key = f"{UNHEALTHY_TRACKER}:{session_id}"
    now = datetime.utcnow().isoformat()
    first_seen = await rdb.get(key)
    if not first_seen:
        await rdb.set(key, now)
        logger.warning(f"Pod {session_id} marked unhealthy: {error}")
    else:
        first = datetime.fromisoformat(first_seen)
        minutes_down = int((datetime.utcnow() - first).total_seconds() // 60)
        if minutes_down >= 5 and minutes_down % 5 == 0:  # Alert every 5 min after first
            mapping = json.loads(await rdb.hget("session_pod_mapping", session_id) or "{}")
            pod_id = mapping.get("pod_id", "unknown")
            await alert_unhealthy_pod(session_id, pod_id, error, minutes_down)
            # Auto-terminate after 10 minutes of being dead
            if minutes_down >= 10:
                logger.critical(f"Auto-terminating dead pod {session_id} after {minutes_down} min")
                from .pod_orchestrator import terminate_session_pod
                await terminate_session_pod(session_id, rdb)
                await rdb.delete(key)

async def mark_pod_healthy(rdb: Redis, session_id: str):
    await rdb.delete(f"{UNHEALTHY_TRACKER}:{session_id}")

async def monitor_all_pods(rdb: Redis):
    while True:
        mapping = await rdb.hgetall("session_pod_mapping")
        for session_id, raw in mapping.items():
            data = json.loads(raw)
            url = data.get("backend_base_url", "").rstrip("/") + "/health"
            try:
                async with httpx.AsyncClient(timeout=8.0) as client:
                    r = await client.get(url)
                    if r.status_code == 200:
                        await mark_pod_healthy(rdb, session_id)
                    else:
                        await mark_pod_unhealthy(rdb, session_id, f"status_{r.status_code}")
            except Exception as e:
                await mark_pod_unhealthy(rdb, session_id, str(e))
        await asyncio.sleep(30)


# 🔹 NEW: function that main.py imports and calls on startup
async def start_pod_monitoring(rdb: Redis) -> None:
    """
    Schedule the background pod monitor loop on the current event loop.
    """
    logger.info("Starting pod monitoring service…")
    loop = asyncio.get_event_loop()
    # Fire-and-forget background task
    loop.create_task(monitor_all_pods(rdb))
    logger.info("Pod monitoring service started (background task scheduled).")