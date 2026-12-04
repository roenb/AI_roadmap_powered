# gateway/app/services/crm_events.py
import httpx
import os
from datetime import datetime

CRM_WEBHOOK_URL = os.getenv("CRM_WEBHOOK_URL")
CRM_AUTH_TOKEN = os.getenv("CRM_AUTH_TOKEN")

async def create_lead_from_registration(email: str, campaign_slug: str, is_free_email: bool):
    if not CRM_WEBHOOK_URL:
        return
    payload = {
        "event": "lead_registered",
        "email": email,
        "campaign": campaign_slug,
        "is_free_email": is_free_email,
        "timestamp": datetime.utcnow().isoformat()
    }
    async with httpx.AsyncClient() as client:
        await client.post(CRM_WEBHOOK_URL, json=payload, headers={"Authorization": f"Bearer {CRM_AUTH_TOKEN}"})