import os
import logging
from typing import Dict, Any
import httpx
import json

logger = logging.getLogger(__name__)

# NOTE: SuiteCRM API access is tricky. The base URL (SUITECRM_API_URL) is used for data,
# but the token endpoint often needs a different structure.
SUITECRM_CLIENT_ID = os.getenv("SUITECRM_CLIENT_ID")
SUITECRM_CLIENT_SECRET = os.getenv("SUITECRM_CLIENT_SECRET")

async def sync_to_suitecrm(report: Dict[str, Any], user_email: str, user_id: int) -> bool:
    """Synchronizes the final readiness report data to SuiteCRM using Password Grant flow."""
    crm_base_url = os.getenv("SUITECRM_API_URL")
    crm_username = os.getenv("SUITECRM_USERNAME")
    crm_password = os.getenv("SUITECRM_PASSWORD")

    if not crm_base_url or not crm_username or not crm_password or not SUITECRM_CLIENT_ID or not SUITECRM_CLIENT_SECRET:
        logger.error("SuiteCRM environment variables (URL, USERNAME, PASSWORD, CLIENT_ID/SECRET) are not fully configured.")
        return False

    crm_payload = {
        "email": user_email,
        "status": "New Lead - AI Report Completed",
        "description": f"AI Readiness Report Score: {report.get('overall_score', 'N/A')}/100.\nRoadmap: {report.get('roadmap_summary', 'N/A')}",
        "name": user_email.split('@')[0], # Simple name extraction
        "score_c": report.get("overall_score"), # Assuming a custom score field
        "report_json_c": str(report) # Storing full report as a string for audit
    }

    try:
        # CRITICAL FIX: SuiteCRM token endpoint often requires /Api/access_token on the base URL
        # We use the provided SUITECRM_API_URL as the base domain.
        token_endpoint = f"{crm_base_url.rstrip('/')}/Api/access_token"
        
        auth_data = {
            "grant_type": "password",
            "client_id": SUITECRM_CLIENT_ID,
            "client_secret": SUITECRM_CLIENT_SECRET,
            "username": crm_username,
            "password": crm_password
        }
        
        # NOTE: SuiteCRM often requires application/vnd.api+json header for token requests
        token_headers = {"Content-Type": "application/json", "Accept": "application/vnd.api+json"}
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            # Step 1: Login to get session ID
            login_response = await client.post(
                token_endpoint,
                headers=token_headers,
                json=auth_data # SuiteCRM 8 may require JSON body
            )
            login_response.raise_for_status()
            access_token = login_response.json().get("access_token")
            
            if not access_token:
                logger.error(f"SuiteCRM login failed: {login_response.text}")
                return False
            
            # Step 2: Use Token for Lead Creation
            # CRITICAL: Use the /Api/V8/Modules endpoint for CRUD operations
            lead_endpoint = f"{crm_base_url.rstrip('/')}/Api/V8/Modules"
            
            api_headers = {
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/vnd.api+json", 
                "Accept": "application/vnd.api+json"
            }
            
            lead_data = {"data": {"type": "Leads", "attributes": crm_payload}}

            lead_response = await client.post(
                lead_endpoint,
                headers=api_headers,
                json=lead_data
            )
            lead_response.raise_for_status()

            logger.info(f"Successfully synchronized lead {user_email} to SuiteCRM.")
            return True
            
    except httpx.HTTPStatusError as e:
        logger.error(f"SuiteCRM API error for {user_email}: {e.response.status_code} - {e.response.text}", exc_info=True)
        return False
    except httpx.RequestError as e:
        logger.error(f"SuiteCRM network error for {user_email}: {e}", exc_info=True)
        return False
    except Exception as e:
        logger.error(f"General error during SuiteCRM sync for {user_email}: {e}", exc_info=True)
        return False
