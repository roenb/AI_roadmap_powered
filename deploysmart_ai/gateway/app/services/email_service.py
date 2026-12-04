# gateway/app/services/email_service.py
import os
import httpx

RESEND_API_KEY = os.getenv("RESEND_API_KEY")
FROM_EMAIL = os.getenv("FROM_EMAIL", "reports@smarttasks.cloud")

async def send_email(to: str, subject: str, text: str, html: str | None = None):
    if not RESEND_API_KEY:
        print(f"[DEV] EMAIL → {to}: {subject}\n{text}")
        return
    payload = {"from": f"SmartTasks <{FROM_EMAIL}>", "to": [to], "subject": subject, "text": text}
    if html: payload["html"] = html
    async with httpx.AsyncClient() as client:
        r = await client.post("https://api.resend.com/emails", headers={"Authorization": f"Bearer {RESEND_API_KEY}"}, json=payload)
        r.raise_for_status()

async def send_magic_code(email: str, code: str):
    await send_email(email, "Your SmartTasks Access Code", f"Your code is {code}\nValid for 10 minutes.")

async def send_share_email(to: str, sender: str, url: str, type: str = "boss"):
    templates = {
        "boss": (f"AI Readiness Report from {sender}", f"Hi,\n\n{sender} completed our AI Readiness Assessment and wanted to share the results.\n\nView report: {url}\n\nBest,\nSmartTasks AI"),
        "team": (f"Team AI Readiness Report from {sender}", f"Hey team,\n\n{sender} ran our AI Readiness Assessment. Here are the results:\n\n{url}\n\nLet’s discuss!\n{sender}")
    }
    subject, body = templates[type]
    await send_email(to, subject, body)
