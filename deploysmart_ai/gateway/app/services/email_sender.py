# gateway/app/services/email_sender.py
import os
import smtplib
from email.message import EmailMessage

def send_magic_code_email(email: str, code: str, campaign_slug: str, locale: str = "en"):
    if os.getenv("APP_ENV") != "production":
        print(f"[DEV] Magic code for {email}: {code}")
        return

    msg = EmailMessage()
    msg["From"] = os.getenv("FROM_EMAIL", "no-reply@smarttasks.cloud")
    msg["To"] = email
    msg["Subject"] = "Your AI Readiness Access Code"

    msg.set_content(
        f"Your access code is {code}\n\n"
        f"Click here to continue: https://smarttasks.cloud/{campaign_slug}?email={email}\n\n"
        f"Code expires in 10 minutes."
    )

    with smtplib.SMTP(os.getenv("SMTP_HOST"), int(os.getenv("SMTP_PORT", "587"))) as s:
        s.starttls()
        s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASS"))
        s.send_message(msg)