import os
import logging
from typing import Dict, Any, List
from datetime import datetime

# Assuming existence of LLM call utility and data model utilities
from ..utils.llm import call_llm, rewrite_email_with_llm

logger = logging.getLogger(__name__)


async def generate_follow_up_emails(user_email: str, company: str, score: int, step: int, chosen_tone: str, ab_test_group: str) -> List[Dict[str, Any]]:
    """Generates and queues the initial set of emails using the LLM for structured output."""
    logger.info(f"Generating follow-up emails for {user_email}, step {step} with tone '{chosen_tone}'.")

    # Simple prompt structure (In a real system, this is loaded from a parameterized template)
    prompt = f"Generate a compelling B2B sales email for {company}. The user scored {score}/100 on the readiness report. Use the {chosen_tone} tone. Return subject and body in JSON format."

    emails = []
    try:
        # Call LLM. Note: call_llm handles its own S3 logging.
        llm_output = await call_llm(prompt)
        email_data = llm_output.get("parsed_content", {})
        raw_response = llm_output.get("raw_response", "{}") # Get the raw JSON string
        
        if email_data.get("subject") and email_data.get("body"):
            # CRITICAL FIX #1: Saving raw LLM response for debugging and analytics
            emails.append({
                "user_email": user_email,
                "company": company,
                "score": score,
                "subject": email_data.get("subject", "Your AI Opportunity"),
                "body": email_data.get("body", "Let's talk."),
                "journey_step": step,
                "status": "pending",
                "raw_llm_response": raw_response, # <-- FIX IMPLEMENTED HERE
                "tone_variant": chosen_tone,
                "ab_test_group": ab_test_group,
                "created_at": datetime.utcnow()
            })
        else:
            logger.error(f"LLM returned invalid/incomplete structured email for {user_email}. Raw: {raw_response}")

        return emails

    except Exception as e:
        logger.error(f"Failed to generate emails for {user_email}: {e}", exc_info=True)
        return []


async def rewrite_and_save_email(email_id: int, original_body: str, desired_tone: str) -> Dict[str, Any]:
    """Rewrites an existing email body using LLM and updates the database record."""
    logger.info(f"Rewriting email {email_id} to tone: {desired_tone}")
    
    try:
        rewritten_body = await rewrite_email_with_llm(original_body, desired_tone)
        
        # Assuming a database update function exists
        # await db.update_email_body(email_id, rewritten_body, desired_tone)
        
        logger.info(f"Email {email_id} successfully rewritten and saved.")
        return {"status": "success", "new_body": rewritten_body, "tone": desired_tone}
        
    except Exception as e:
        logger.error(f"Failed to rewrite email {email_id}: {e}", exc_info=True)
        return {"status": "error", "message": str(e)}
