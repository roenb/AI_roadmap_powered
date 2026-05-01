import os
import boto3
from botocore.exceptions import ClientError
from typing import Dict, Any, Optional
from jinja2 import Environment, select_autoescape, FileSystemLoader
from datetime import datetime
from ..utils.logging import logger

# --- Configuration and Constants ---
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
SES_SENDER = os.getenv("SES_SENDER_EMAIL", "report@aireadiness.com")
APP_ORIGIN = os.getenv("APP_ORIGIN", "http://localhost:3000")

# --- Jinja2 Templating Setup ---
# We'll rely on the template file being present in the correct path 
env = Environment(
    loader=FileSystemLoader(os.path.join(os.path.dirname(__file__), '..', 'templates')),
    autoescape=select_autoescape(['html', 'xml']),
    trim_blocks=True, 
    lstrip_blocks=True
)

async def send_gvs_report(
    recipient_email: str,
    occupation: str,
    risk_model: str,
    final_risk_percent: float,
    personal_adjustment: float,
    survey_results: Dict[str, Any]
) -> bool:
    """Sends a personalized GVS report via AWS SES.
    
    Requires AWS credentials (via IAM role/profile) and SES_SENDER_EMAIL config.
    Returns True on successful queueing, False otherwise.
    """
    if not recipient_email or not SES_SENDER:
        logger.warning("ses_report_skipped", extra={"reason": "Missing recipient or sender."})
        return False
    
    try:
        # CRITICAL: Boto3 client initialization (relies on environment for credentials)
        ses_client = boto3.client('ses', region_name=AWS_REGION)
        
        # 1. Load and Render Template
        template = env.get_template('gvs_report_email.html')
        email_body = template.render(
            recipient_email=recipient_email,
            occupation=occupation,
            risk_model=risk_model,
            final_risk_percent=final_risk_percent,
            personal_adjustment=personal_adjustment,
            survey_results=survey_results,
            app_origin=APP_ORIGIN,
            now=datetime.utcnow
        )
        
        subject = f"Your Personalized AI Readiness Forecast for {occupation}"
        
        # 2. Call SES
        response = ses_client.send_email(
            Source=SES_SENDER,
            Destination={
                'ToAddresses': [recipient_email],
            },
            Message={
                'Subject': {
                    'Data': subject,
                    'Charset': 'UTF-8'
                },
                'Body': {
                    'Html': {
                        'Data': email_body,
                        'Charset': 'UTF-8'
                    },
                    'Text': {
                        'Data': f"Your Personalized AI Readiness Report for {occupation} is ready. Overall Risk Change: {final_risk_percent:.1f}%. Access your full dashboard at {APP_ORIGIN}/forecast",
                        'Charset': 'UTF-8'
                    }
                }
            }
        )
        
        logger.info("ses_email_queued", extra={
            "to": recipient_email,
            "message_id": response['MessageId']
        })
        return True
        
    except ClientError as e:
        logger.error("ses_client_error", extra={
            "error_code": e.response['Error']['Code'],
            "error_message": e.response['Error']['Message'],
            "recipient": recipient_email
        })
        return False
    except Exception as e:
        logger.error("ses_general_error", extra={
            "error": str(e),
            "recipient": recipient_email
        })
        return False
