# ai_pod/app/routes/session.py
import os
import uuid
import jwt
import httpx
import json
try:  # optional: only needed for the AWS session path
    import boto3
except ImportError:  # pragma: no cover
    boto3 = None
from typing import Optional, Dict, Any
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, EmailStr

from ..dependencies.redis_client import get_redis  # ← FIXED: correct import
from ..security.login_codes import verify_and_consume_code
from ..security.auth import get_secret_key, ALGORITHM, require_user
from ..utils.logging import logger
from ..rate_limit import limiter  # Rate limiter

from redis.asyncio import Redis

router = APIRouter(tags=["session"])

SESSION_MODE = os.getenv("SESSION_MODE", "local").lower()  # 'local' or 'aws'

# --- Configuration ---
LOCAL_WS_BASE = os.getenv("LOCAL_WS_BASE", "ws://ai-pod:8002")
LOCAL_BACKEND_BASE_URL = LOCAL_WS_BASE.replace('ws://', 'http://')

# AWS config (only used when SESSION_MODE=aws)
ECS_CLUSTER = os.getenv("ECS_CLUSTER_NAME", "smarttasks-readiness")
ECS_TASK_DEF = os.getenv("ECS_TASK_DEFINITION", "readiness-pod-task-def")
ECS_SUBNETS = [s.strip() for s in os.getenv("ECS_SUBNETS", "").split(",") if s.strip()]
ECS_SECURITY_GROUPS = [g.strip() for g in os.getenv("ECS_SECURITY_GROUPS", "").split(",") if g.strip()]
PODS_WS_BASE_URL = os.getenv("PODS_WS_BASE_URL", "wss://pods.smarttasks.cloud").rstrip('/')
JWT_TTL_HOURS = int(os.getenv("JWT_TTL_HOURS", "4"))


class VerifySlugBody(BaseModel):
    email: EmailStr
    code: str
    user_slug: str


class SessionInfo(BaseModel):
    session_id: str
    backend_base_url: str
    region: str
    url_path: str
    pod_id: Optional[str] = None


class StartSessionResponse(BaseModel):
    status: str
    token: Optional[str] = None
    region: str
    session: Optional[SessionInfo] = None
    error: Optional[str] = None


async def _allocate_pod_for_user(
    email: str,
    region: str,
    session_id: str,
    metadata: Dict[str, Any]
) -> SessionInfo:
    """Allocate or map to a pod based on SESSION_MODE."""
    campaign_slug = metadata.get('campaign_slug', 'ai-readiness-roadmap-accelerator')
    user_segment = email.split('@')[0].split('.')[0] if '@' in email else 'anon'
    url_path = f"/{campaign_slug}/{user_segment}-{session_id[:8]}"
    user_id = email  # Using email as user_id for simplicity

    # Record active session in Redis (for TTL tracking / cleanup)
    session_record = {
        "user_id": user_id,
        "session_id": session_id,
        "region": region,
        "pod_id": "",
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=JWT_TTL_HOURS)).isoformat(),
    }
    rdb = get_redis()
    await rdb.set(
        f"active_session:{session_id}",
        json.dumps(session_record),
        ex=JWT_TTL_HOURS * 3600
    )

    if SESSION_MODE == "local":
        backend_url = LOCAL_BACKEND_BASE_URL
        logger.info(f"[LOCAL] Mapped to shared pod: {backend_url} for {email}")
        return SessionInfo(
            session_id=session_id,
            backend_base_url=backend_url,
            region=region,
            url_path=url_path,
            pod_id="local-shared",
        )

    if SESSION_MODE == "aws":
        if not boto3:
            raise RuntimeError("Boto3 not installed but SESSION_MODE=aws")

        ecs = boto3.client("ecs", region_name=region or 'us-east-1')
        try:
            resp = ecs.run_task(
                cluster=ECS_CLUSTER,
                taskDefinition=ECS_TASK_DEF,
                count=1,
                launchType="FARGATE",
                networkConfiguration={
                    "awsvpcConfiguration": {
                        "subnets": ECS_SUBNETS,
                        "securityGroups": ECS_SECURITY_GROUPS,
                        "assignPublicIp": "ENABLED",
                    }
                },
                overrides={
                    "containerOverrides": [{
                        "name": os.getenv("ECS_CONTAINER_NAME", "ai-pod"),
                        "environment": [
                            {"name": "SESSION_ID", "value": session_id},
                            {"name": "USER_ID", "value": user_id},
                            {"name": "REGION", "value": region},
                            {"name": "ALLOW_ANON", "value": str(metadata.get('consents', {}).get('anonymous_training', False))},
                            {"name": "ALLOW_CONTACT", "value": str(metadata.get('consents', {}).get('contact_expert', False))},
                            {"name": "PARENT_CONTROL_PLANE", "value": os.getenv("CONTROL_PLANE_URL", "http://gateway:8002")},
                            {"name": "POD_TO_CONTROL_TOKEN", "value": os.getenv("POD_TO_CONTROL_TOKEN", "secure-token")},
                        ],
                    }]
                },
                tags=[
                    {"key": "SessionId", "value": session_id},
                    {"key": "UserId", "value": user_id},
                ]
            )
            task_arn = resp['tasks'][0]['taskArn']
            logger.info(f"[AWS] Launched task for {email}: {task_arn}")
        except Exception as e:
            logger.error(f"ECS run_task failed: {str(e)}")
            raise HTTPException(status_code=500, detail="Failed to launch AI Pod")

        backend_url = f"{PODS_WS_BASE_URL}{url_path}"
        return SessionInfo(
            session_id=session_id,
            backend_base_url=backend_url,
            region=region,
            url_path=url_path,
            pod_id=task_arn.split('/')[-1],
        )

    raise HTTPException(status_code=500, detail=f"Invalid SESSION_MODE: {SESSION_MODE}")


async def _terminate_session_pod(session_id: str) -> None:
    """Terminate pod and clean up session record."""
    logger.info(f"Terminating session: {session_id}")

    rdb = get_redis()
    session_key = f"active_session:{session_id}"
    session_data_raw = await rdb.get(session_key)
    if session_data_raw:
        session_data = json.loads(session_data_raw)
        pod_id = session_data.get('pod_id')
        await rdb.delete(session_key)
    else:
        pod_id = None

    if SESSION_MODE == "local":
        logger.info(f"[LOCAL] Shared pod — no termination needed for {session_id}")
        return

    if SESSION_MODE == "aws" and pod_id:
        # In real AWS: ecs.stop_task(...)
        logger.warning(f"[AWS] Simulated termination for task {pod_id} (session {session_id})")
        # ecs.stop_task(cluster=ECS_CLUSTER, task=pod_id, reason="Session ended")


async def _create_jwt_token(user_id: str, email: str, region: str, session_id: str) -> str:
    """Create JWT with session info."""
    now = datetime.now(timezone.utc)
    payload = {
        "id": user_id,
        "email": email,
        "region": region,
        "session_id": session_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=JWT_TTL_HOURS)).timestamp()),
    }
    return jwt.encode(payload, get_secret_key(), algorithm=ALGORITHM)


@router.post("/verify-slug", response_model=StartSessionResponse)
@limiter.limit("10/minute")  # Rate limit: 10 requests per minute
async def verify_slug(
    body: VerifySlugBody,
    request: Request,  # Required for slowapi limiter
    rdb: Redis = Depends(get_redis),
):
    """Verify login code/slug and start session (creates JWT + pod mapping)."""
    email = body.email.lower()

    ok, metadata_raw, reason = await verify_and_consume_code(rdb, email, body.code)
    if not ok:
        logger.warning(f"Verification failed for {email}: {reason}")
        raise HTTPException(status_code=400, detail=f"Verification failed: {reason}")

    metadata = metadata_raw or {}
    region = metadata.get('region', 'cloud')
    user_id = email  # Using email as ID for simplicity
    session_id = str(uuid.uuid4())

    session_info = await _allocate_pod_for_user(email, region, session_id, metadata)
    token = await _create_jwt_token(user_id, email, region, session_id)

    return StartSessionResponse(
        status="ok",
        token=token,
        region=region,
        session=session_info
    )


@router.post("/end", status_code=status.HTTP_204_NO_CONTENT)
async def end_session(body: Dict[str, str]):
    """End session and trigger pod termination."""
    session_id = body.get("session_id")
    if not session_id:
        raise HTTPException(status_code=400, detail="Missing session_id")

    await _terminate_session_pod(session_id)
    return None