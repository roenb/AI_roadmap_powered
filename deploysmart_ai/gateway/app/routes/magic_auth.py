# gateway/app/routes/magic_auth.py
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel, EmailStr
import os
from datetime import datetime
from ..dependencies.redis_client import get_redis
from ..security.login_codes import generate_login_code, store_login_code, verify_and_consume_code, is_free_email
from ..security.auth import create_access_token
from ..services.email_sender import send_magic_code_email
from ..services.crm_events import create_lead_from_registration

router = APIRouter(prefix="/auth", tags=["magic-auth"])
DEV_MAGIC_CODE = os.getenv("DEV_MAGIC_CODE", "000000")

class RequestCodeRequest(BaseModel):
    email: EmailStr
    campaign_slug: str = "ai-readiness"
    locale: str = "en"

class VerifyCodeRequest(BaseModel):
    email: EmailStr
    code: str
    campaign_slug: str = "ai-readiness"

@router.post("/request-code")
async def request_code(body: RequestCodeRequest, background: BackgroundTasks, rdb = Depends(get_redis)):
    email = body.email.lower()
    if is_free_email(email):
        background.add_task(create_lead_from_registration, email=email, campaign_slug=body.campaign_slug, is_free_email=True)
        return {"status": "free_email_blocked", "requires_business_email": True}
    code = generate_login_code()
    await store_login_code(rdb, email, code)
    background.add_task(send_magic_code_email, email=email, code=code, campaign_slug=body.campaign_slug, locale=body.locale)
    background.add_task(create_lead_from_registration, email=email, campaign_slug=body.campaign_slug, is_free_email=False)
    return {"status": "code_sent", "email": email}

@router.post("/verify-code")
async def verify_code(body: VerifyCodeRequest, rdb = Depends(get_redis)):
    email = body.email.lower()
    code = body.code.strip()
    if os.getenv("APP_ENV") == "dev" and code == DEV_MAGIC_CODE:
        valid = True
    else:
        valid, metadata, _ = await verify_and_consume_code(rdb, email, code)
    if not valid:
        raise HTTPException(status_code=400, detail="Invalid or expired code")
    token = create_access_token({"sub": email, "email": email})
    return {"token": token, "region": "eu-central-1" if email.endswith(".de") else "us-east-1"}
