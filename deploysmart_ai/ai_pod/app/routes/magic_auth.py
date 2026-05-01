from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from typing import Dict, Any, Optional
import os
import secrets

from ..dependencies.redis_client import get_redis
from ..security.login_codes import (
    generate_login_code,
    store_login_code,
    is_free_email,
) 
from ..utils.logging import logger
from ..rate_limit import limiter # Import assumed Rate Limiter

from redis.asyncio import Redis

router = APIRouter(tags=["auth"])


# --- Pydantic Models ---
class RequestCodeBody(BaseModel):
    email: EmailStr
    region: str = Field(default="cloud")
    campaign_slug: str = Field(default="ai-readiness-roadmap-accelerator")
    consents: Dict[str, bool] = Field(default_factory=dict)


class ContactRequestBody(BaseModel):
    email: EmailStr
    name: str
    company: str
    region: str = Field(default="cloud")
    campaign_slug: str = Field(default="ai-readiness-roadmap-accelerator")


class RequestCodeResponse(BaseModel):
    status: str
    dev_bypass_code: Optional[str] = None
    redirect_path: Optional[str] = None
    user_slug: Optional[str] = None
    requires_business_email: bool = False


# --- Helper Services (Mocks) ---
async def send_login_code_email(to_email: str, code: str, region: str) -> None:
    # In a real app, integrate with AWS SES / SendGrid here
    logger.info(
        f"[EMAIL_SERVICE] Sending magic link/OTP for {to_email} ({region}) with code: {code}"
    )
    pass


async def create_unverified_user_session(email: str, region: str, consents: Dict[str, bool]) -> str:
    """Mocks creation of a temporary slug to verify code against (for deep linking)."""
      # Generate a unique slug for the session URL (e.g. /accelerator/7fA9kQ2)
    user_slug = secrets.token_urlsafe(8)
    return user_slug


async def trigger_crm_contact_request(body: ContactRequestBody) -> None:
    """Triggers CRM pipeline for non-business leads."""
      logger.info(f"[CRM_HUB] Contact request queued: {body.email} from {body.company}")
    pass


# --- Endpoints ---

@router.post("/register-email", response_model=RequestCodeResponse)
@limiter.limit("5/minute") # Apply Rate Limiting
async def register_email(
    body: RequestCodeBody,
    rdb: Redis = Depends(get_redis),
):
    email = body.email.lower()
    region = body.region.lower()
    campaign_slug = body.campaign_slug
    
    if is_free_email(email):
        # Free email detected: don't generate code, trigger frontend to show 'schedule call' UI
        return RequestCodeResponse(
            status="free_email_blocked",
            requires_business_email=True,
        )

    code = generate_login_code()
    
    # Store the code and its metadata (region, consents, campaign_slug) for later retrieval by /verify-slug
    metadata = {
        "region": region,
        "consents": body.consents,
        "campaign_slug": campaign_slug,
    }
    await store_login_code(rdb, email, code, metadata)

    # 1. Send via SES (or log in dev)
    await send_login_code_email(email, code, region)

    # 2. Create unverified user session / slug (unique URL)
    user_slug = await create_unverified_user_session(email, region, body.consents)

    response_data = RequestCodeResponse(
        status="ok",
        user_slug=user_slug,
        # This URL path is used to uniquely identify the user's session slug in the frontend
        redirect_path=f"/{campaign_slug}/{user_slug}?email={email}",
    )

    # CRITICAL: Dev bypass check for non-production environments
    if os.getenv("DEV_EMAIL_BYPASS", "false").lower() == "true" and os.getenv("ENV") != "production":
        response_data.dev_bypass_code = os.getenv("DEV_MAGIC_CODE") or code

    return response_data


@router.post("/request-call", status_code=status.HTTP_200_OK)
@limiter.limit("1/minute") # Apply Rate Limiting
async def contact_request(body: ContactRequestBody):
    """Lead capture endpoint for users with non-business emails."""
      if not body.name or not body.company:
        raise HTTPException(status_code=400, detail="Name and Company are required fields.")

    await trigger_crm_contact_request(body)
    return {"status": "ok", "message": "Contact request accepted."}
