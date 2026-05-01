# gateway/app/utils/pod_orchestrator.py

import os
import uuid
import boto3
import logging
import httpx
from typing import Dict, Any, Optional

from fastapi import HTTPException

logger = logging.getLogger(__name__)

APP_MODE = os.getenv("APP_MODE", "local")

# --- AWS Configuration (Required for AWS Mode) ---
ECS_CLUSTER = os.getenv("ECS_CLUSTER_NAME", "smarttasks-ai-pods")
ECS_TASK_DEF = os.getenv("ECS_TASK_DEFINITION", "readiness-pod:1")
ECS_SUBNETS = [s.strip() for s in os.getenv("ECS_SUBNETS", "").split(",") if s.strip()]
ECS_SECURITY_GROUPS = [g.strip() for g in os.getenv("ECS_SECURITY_GROUPS", "").split(",") if g.strip()]
PODS_WS_BASE_URL = os.getenv("PODS_WS_BASE_URL", "https://pods.smarttasks.cloud").rstrip('/')
ECS_CONTAINER_NAME = os.getenv("ECS_CONTAINER_NAME", "ai-pod")

# --- Local Configuration ---
LOCAL_BACKEND_BASE_URL = os.getenv("LOCAL_BACKEND_BASE_URL", "http://ai-pod:8002")


# -------------------------------------------------------------------
# Internal implementations (prefixed with _)
# -------------------------------------------------------------------

async def _allocate_pod_for_user(
    user_id: str,
    region: str,
    session_id: str,
    metadata: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Launches or assigns an ephemeral AI pod and returns its base URL.
    This is the core implementation used by the public helper below.
    """

    campaign_slug = metadata.get('campaign_slug', 'ai-readiness-roadmap')
    user_segment = user_id.split('@')[0].split('.')[0] if '@' in user_id else 'anon'
    # The URL path the NGINX/ALB ingress will use to route to this specific pod
    url_path = f"/{campaign_slug}/{user_segment}-{session_id[:8]}"

    # Extract consented environment variables
    consents = metadata.get('consents', {})
    allow_anon = consents.get('anonymous_training', False)
    allow_contact = consents.get('contact_expert', False)

    if APP_MODE == "local":
        # Local dev: map to the shared 'ai-pod' container in docker-compose
        backend_url = LOCAL_BACKEND_BASE_URL
        logger.info(f"[LOCAL-DEV] Using fixed backend URL: {backend_url} for {user_id}")

        return {
            "session_id": session_id,
            "backend_base_url": backend_url,
            "region": region,
            "url_path": url_path,
            "pod_id": "dev-single",
        }

    if APP_MODE == "aws":
        # AWS Production: Launch a Fargate task
        if not boto3:
            logger.error("Boto3 not installed but APP_MODE=aws.")
            raise RuntimeError("AWS SDK missing.")

        ecs = boto3.client("ecs", region_name=region or 'us-east-1')

        env_overrides = [
            {"name": "SESSION_ID", "value": session_id},
            {"name": "USER_ID", "value": user_id},
            {"name": "REGION", "value": region},
            {"name": "ALLOW_ANON", "value": str(allow_anon)},
            {"name": "ALLOW_CONTACT", "value": str(allow_contact)},
            {
                "name": "GATEWAY_INTERNAL_URL",
                "value": os.getenv("GATEWAY_INTERNAL_URL"),
            },  # For Pod to call Gateway on shutdown
            {
                "name": "POD_TO_CONTROL_TOKEN",
                "value": os.getenv("POD_TO_CONTROL_TOKEN"),
            },  # For secure pod-to-gateway push
        ]

        try:
            resp = ecs.run_task(
                cluster=ECS_CLUSTER,
                taskDefinition=ECS_TASK_DEF,
                launchType="FARGATE",
                count=1,
                networkConfiguration={
                    "awsvpcConfiguration": {
                        "subnets": ECS_SUBNETS,
                        "securityGroups": ECS_SECURITY_GROUPS,
                        "assignPublicIp": "ENABLED",
                    }
                },
                overrides={
                    "containerOverrides": [
                        {
                            "name": ECS_CONTAINER_NAME,
                            "environment": env_overrides,
                        }
                    ]
                },
                tags=[
                    {"key": "SessionId", "value": session_id},
                    {"key": "UserId", "value": user_id},
                ],
            )
            task_arn = resp["tasks"][0]["taskArn"]
            logger.info(f"[AWS-ECS] Launching task for {user_id}, task_arn: {task_arn}")

        except Exception as e:
            logger.error(f"ECS run_task failed: {e}")
            raise HTTPException(
                status_code=500, detail="Failed to launch AI Pod service."
            ) from e

        # We assume the AWS infra provides a base URL pattern via ALB/Ingress
        backend_url = f"{PODS_WS_BASE_URL}{url_path}"

        return {
            "session_id": session_id,
            "backend_base_url": backend_url,
            "region": region,
            "url_path": url_path,
            "pod_id": task_arn.split("/")[-1],
        }

    raise RuntimeError(f"Invalid APP_MODE configuration: {APP_MODE}")


async def _terminate_session_pod(session_id: str) -> None:
    """
    Terminate the user's ephemeral pod.
    NOTE: For local mode we don't actually tear anything down, just log.
    """
    logger.info(f"Processing session termination signal for: {session_id}")

    # 1. Look up Task ARN (if stored in Redis/DB) and terminate the ECS task.
    # (Omitted actual lookup for brevity, assuming DB lookup based on session_id)
    pod_id = "mock-task-id"  # Placeholder for retrieved Task ARN

    if APP_MODE == "local":
        logger.info(f"[LOCAL-DEV] Skipping teardown for shared pod: {session_id}")
        return

    if APP_MODE == "aws" and pod_id:
        if not boto3:
            logger.error("Boto3 not available for AWS teardown.")
            return

        try:
            # ecs.stop_task(cluster=ECS_CLUSTER, task=pod_id, reason="User session ended")
            ecs = boto3.client("ecs", region_name="us-east-1")
            logger.warning(
                f"[AWS-ECS] Simulated ECS task termination signal sent for: "
                f"{session_id} (Pod ID: {pod_id})."
            )
        except Exception as e:
            logger.error(
                f"Error simulating ECS task termination for {session_id}: {e}"
            )
            return


# -------------------------------------------------------------------
# Public API used by routes and services
#   - matches imports in routes/session.py and services/pod_monitor.py
# -------------------------------------------------------------------

async def allocate_pod_for_user(
    user_id: str,
    session_id: str,
    region: str = "eu-central-1",
    metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Public wrapper with the signature expected by the session routes:

        await allocate_pod_for_user(user["sub"], session_id, user.get("region", "eu-central-1"))

    You can optionally pass `metadata` (consents, campaign_slug, etc.).
    """
    if metadata is None:
        metadata = {}

    return await _allocate_pod_for_user(
        user_id=user_id,
        region=region,
        session_id=session_id,
        metadata=metadata,
    )


async def terminate_session_pod(session_id: str, rdb: Any = None) -> None:
    """
    Public wrapper with the signature expected by:

      - routes/session.py:   await terminate_session_pod(session_id, rdb)
      - services/pod_monitor: await terminate_session_pod(session_id, rdb)

    `rdb` is optional and used for Redis cleanup if provided.
    """
    # Best-effort Redis cleanup; failures should not block pod teardown
    if rdb is not None:
        try:
            # Remove mapping of session -> pod info
            await rdb.hdel("session_pod_mapping", session_id)
            # Remove any active session tracking key
            await rdb.delete(f"active_session:{session_id}")
        except Exception as e:
            logger.warning(
                "Failed to clean Redis for session %s during termination: %s",
                session_id,
                e,
            )

    await _terminate_session_pod(session_id)