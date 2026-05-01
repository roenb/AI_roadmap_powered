from fastapi import APIRouter
from ..utils.database import get_db_connection
from ..services.email_generator import generate_follow_up_emails
from ..services.crm_sync import sync_to_suitecrm 

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.post("/final-report")
async def receive_final_report(payload: dict):
    conn = get_db_connection()
    user_id = payload.get("user_id")
    report = payload.get("report_data", {})
    # Note: user_id is currently used for the email, assuming it's the verified user email.

    # 1. Save report (assuming existing logic handles this)

    # 2. Sync to SuiteCRM 
    crm_sync_success = await sync_to_suitecrm(report, user_id, user_id) 

    # 3. Generate follow-up emails
    emails = await generate_follow_up_emails(report, user_id)
    
    for email in emails:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO follow_up_emails 
            (user_email, company, score, subject, body, raw_llm_response, journey_step, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (email["user_email"], email["company"], email["score"],
              email["subject"], email["body"], email["raw_llm_response"], email["journey_step"], "pending"))
    conn.commit()

    conn.close()
    return {"status": "received", "emails_queued": len(emails), "crm_sync": "success" if crm_sync_success else "failed"}
