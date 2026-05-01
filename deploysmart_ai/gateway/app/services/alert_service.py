# gateway/app/services/alert_service.py
import httpx
import os
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

SLACK_WEBHOOK = os.getenv("SLACK_ALERT_WEBHOOK")
ALERT_EMAIL_TO = os.getenv("ALERT_EMAIL_TO")
FROM_EMAIL = os.getenv("FROM_EMAIL", "alerts@smarttasks.cloud")

async def send_slack_alert(message: str):
    if not SLACK_WEBHOOK:
        logger.warning(f"SLACK_WEBHOOK not set — would alert: {message}")
        return
    payload = {"text": f":warning: *SmartTasks AI Pod Alert*\n{message}"}
    try:
        async with httpx.AsyncClient() as client:
            await client.post(SLACK_WEBHOOK, json=payload, timeout=10)
    except Exception as e:
        logger.error(f"Failed to send Slack alert: {e}")

async def send_email_alert(subject: str, body: str):
    if not ALERT_EMAIL_TO:
        logger.warning(f"ALERT_EMAIL_TO not set — would email: {subject}")
        return
    from ..services.email_service import send_email
    await send_email(ALERT_EMAIL_TO, f"[URGENT] {subject}", body)

async def alert_unhealthy_pod(session_id: str, pod_id: str, error: str, duration_minutes: int):
    timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    message = (
        f"*Unhealthy Pod Detected*\n"
        f"• Session: `{session_id}`\n"
        f"• Pod ID: `{pod_id}`\n"
        f"• Down for: {duration_minutes} minutes\n"
        f"• Error: `{error}`\n"
        f"• Time: {timestamp}\n"
        f"• Action: Auto-terminating and notifying user"
    )
    await send_slack_alert(message)
    await send_email_alert("Unhealthy AI Pod — Action Taken", message)
