# gateway/app/routes/session.py

from fastapi import APIRouter, Depends, HTTPException, Form
from typing import Any, Dict

import uuid
import json

from redis.asyncio import Redis

from ..dependencies.redis_client import get_redis
from ..security.auth import require_user
from ..services.pod_orchestrator import allocate_pod_for_user, terminate_session_pod

router = APIRouter(prefix="/api/session", tags=["session"])


@router.post("/start")
async def start_session(
    user: Dict[str, Any] = Depends(require_user),
    rdb: Redis = Depends(get_redis),
):
    """
    Start a new AI session, allocate (or attach to) a pod, and store mapping in Redis.
    """
    session_id = str(uuid.uuid4())

    # You can extend this later with campaign_slug / consents, etc.
    metadata: Dict[str, Any] = {}

    pod = await allocate_pod_for_user(
        user_id=user["id"],                          # from JWT payload
        region=user.get("region", "eu-central-1"),
        session_id=session_id,
        metadata=metadata,
    )

    # Store session → pod mapping for the pod monitor / status API
    await rdb.hset(
        "session_pod_mapping",
        session_id,
        json.dumps(
            {
                "session_id": session_id,
                "backend_base_url": pod["backend_base_url"],
                "region": pod["region"],
                "url_path": pod["url_path"],
                "pod_id": pod["pod_id"],
            }
        ),
    )

    return pod


@router.post("/end")
async def end_session(
    session_id: str = Form(...),
    user: Dict[str, Any] = Depends(require_user),
    rdb: Redis = Depends(get_redis),
):
    """
    Explicitly end a session and tear down its pod (in AWS mode).
    In local dev this is a no-op for the shared pod, but we still
    clean up Redis state.
    """
    await terminate_session_pod(session_id)
    await rdb.hdel("session_pod_mapping", session_id)
    return {"status": "terminated"}


@router.get("/{session_id}/status")
async def session_status(
    session_id: str,
    rdb: Redis = Depends(get_redis),
):
    """
    Check the current session → pod mapping.
    Used by admin / monitoring tooling.
    """
    raw = await rdb.hget("session_pod_mapping", session_id)
    if not raw:
        raise HTTPException(status_code=404, detail="Session not found")
    return json.loads(raw)