import logging
import json
import asyncio
import os
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.security.auth import require_user

router = APIRouter()
logger = logging.getLogger(__name__)

class ShareRequest(BaseModel):
    url: str
    share_id: str
    type: str = "forecast" # forecast | journey

@router.post("/api/share/generate-card", status_code=status.HTTP_202_ACCEPTED)
async def generate_share_card(
    request: ShareRequest,
    user: Dict[str, Any] = Depends(require_user)
):
    """Triggers an asynchronous task to generate a high-quality viral share image (screenshot)."""
    # NOTE: Screenshot generation (Puppeteer/Playwright) is resource-intensive
    # and must be run in a dedicated, isolated microservice (e.g., a 'Screenshot Pod').
    
    user_id = user.get("id", "anon")
    logger.info(f"User {user_id} requested share card for {request.type} with share_id {request.share_id}.")
    
    DOMAIN_WHITELIST = os.getenv("DOMAIN_WHITELIST", "http://localhost")
    
    # 1. Validate the URL points to an allowed domain (security step)
    if not request.url.startswith(DOMAIN_WHITELIST):
        logger.warning(f"Rejected share card request for unapproved URL: {request.url}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid share URL domain.")

    # 2. Trigger the asynchronous screenshot service (MOCK: Replace with actual service call)
    async def trigger_screenshot_service():
        try:
            # Example: call an internal Screenshot Microservice here via HTTP/Kafka/SQS
            # await ScreenshotService.generate_async(request.url, request.share_id, request.type)
            logger.info(f"Async screenshot task successfully triggered for {request.share_id} (Simulated).")
            # Simulate the necessary I/O delay
            await asyncio.sleep(0.01)
        except Exception as e:
            logger.error(f"Failed to trigger screenshot service for {request.share_id}: {e}")

    # Run as a background task immediately using FastAPI's event loop
    asyncio.create_task(trigger_screenshot_service())

    return {"status": "pending", "message": "Share card generation started in the background. Share will be available shortly."}
