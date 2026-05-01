# ai_pod/app/routes/readiness.py
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from typing import Dict, Any, Optional
import redis

# Correct imports — use ai_pod root package
from ..security.auth import require_user
from ..dependencies.redis_client import get_redis  # ← FIXED: use get_redis (not get_redis_client)

router = APIRouter(prefix="/readiness", tags=["Readiness"])
logger = logging.getLogger(__name__)


class ReadinessSubmission(BaseModel):
    job_title: str
    industry: Optional[str] = None
    company_size: Optional[str] = None
    current_ai_usage: int
    consent_anonymous_training: bool
    consent_contact_expert: bool
    # Add other survey fields here


@router.post("/submit", status_code=status.HTTP_202_ACCEPTED)
async def submit_readiness(
    data: ReadinessSubmission,
    user: Dict[str, Any] = Depends(require_user),
    redis_client: redis.Redis = Depends(get_redis)  # ← FIXED: use get_redis
):
    """Submit readiness survey and invalidate the user's forecast cache to trigger personalization."""
    user_id = user.get("id")
    if not user_id:
        logger.error("Authenticated user missing ID during readiness submission.")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User identifier required for submission."
        )

    # 1. Log submission (placeholder for DB save)
    logger.info(
        f"Readiness survey submitted by user {user_id} for job: {data.job_title}. "
        f"Consent anonymous: {data.consent_anonymous_training}, contact expert: {data.consent_contact_expert}"
    )
    # In real system: await db.save_survey(user_id, data.model_dump())

    # 2. Invalidate forecast cache keys for this user
    try:
        cache_keys = redis_client.keys(f"forecast:{user_id}:*")
        if cache_keys:
            deleted_count = redis_client.delete(*cache_keys)
            logger.info(f"Invalidated {deleted_count} forecast cache keys for user {user_id}.")
        else:
            logger.debug(f"No forecast cache keys found for user {user_id}.")
    except redis.RedisError as e:
        logger.error(f"Redis error during cache invalidation for user {user_id}: {str(e)}", exc_info=True)

    return {
        "status": "success",
        "message": "Readiness submitted. Your personalized forecast is being generated."
    }