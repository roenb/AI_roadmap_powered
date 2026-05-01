import os
import httpx
import logging
from fastapi import HTTPException

logger = logging.getLogger(__name__)

RESEND_API_KEY = os.getenv("RESEND_API_KEY")
FROM_EMAIL = os.getenv("FROM_EMAIL", "no-reply@smarttasks.cloud")
DEV_EMAIL_BYPASS = os.getenv("DEV_EMAIL_BYPASS", "false").lower() == "true"

async def send_verification_email(email: str, code: str, region: str) -> None:
    """Sends the verification code to the user via a robust email service (Resend preferred)."""
    
    if DEV_EMAIL_BYPASS:
        logger.warning(f"[DEV_BYPASS] Email code for {email} ({region}): {code}")
        return

    magic_link = f"https://app.smarttasks.cloud/{{region}}/verify-code?email={email}&code={code}"

    html_content = f"""
    <h2>Welcome to SmartTasks AI CoPilot</h2>
    <p>Your one-time login code is: <strong>{code}</strong></p>
    <p>Or, click the magic link below (expires in 10 minutes):</p>
    <p><a href="{magic_link}" style="padding:12px 24px;background:#4A90E2;color:white;border-radius:8px;text-decoration:none;">Verify & Launch Session</a></p>
    <p>The code is valid for 10 minutes.</p>
    """

    payload = {
        "from": f"SmartTasks AI <{FROM_EMAIL}>",
        "to": [email],
        "subject": "Your SmartTasks AI Access Code",
        "html": html_content
    }

    if not RESEND_API_KEY:
        logger.error("RESEND_API_KEY not configured. Cannot send production email.")
        # In production, this must crash/raise HTTPException(500)
        return

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {RESEND_API_KEY}",
                    "Content-Type": "application/json"
                },
                json=payload
            )
            response.raise_for_status() # Raise HTTPStatusError for bad responses
            logger.info(f"Email sent successfully to {email} via Resend.")
    except httpx.HTTPStatusError as e:
        logger.error(f"Failed to send email via Resend (HTTP {e.response.status_code}): {e.response.text}")
        raise HTTPException(status_code=500, detail="Email service failed.") from e
    except Exception as e:
        logger.error(f"Unexpected error during email sending: {e}")
        raise HTTPException(status_code=500, detail="Email service failed.") from e
