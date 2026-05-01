from typing import Dict, Any
import json
import logging

# Placeholder stubs for real services
async def enqueue_task(queue_name: str, message: str) -> None:
    logger.info("Simulating task enqueue to %s: %s", queue_name, message[:100] + "...")
    # In a real app, this would be await redis_client.lpush(queue_name, message) or similar.
    pass

logger = logging.getLogger(__name__)


async def enqueue_enrichment_for_readiness(
    readiness_id: str,
    report_payload: Dict[str, Any],
) -> None:
    """
    Push a compact message to the global enrichment queue.
    The global LLM container + SuiteCRM helper service will pick this up.
    """
    # Safely extract fields, defaulting to None/empty dict if missing
    company = report_payload.get("company_name")
    industry = report_payload.get("industry")
    ai_maturity = report_payload.get("ai_maturity")
    overall_score = report_payload.get("overall_score")
    consent_anonymous_training = report_payload.get("consent_anonymous_training", False)
    consent_contact_expert = report_payload.get("consent_contact_expert", False)
    follow_up_answers = report_payload.get("follow_up_answers", {})
    
    msg = {
        "type": "READINESS_ENRICHMENT",
        "readiness_id": readiness_id,
        "company": company,
        "industry": industry,
        "ai_maturity": ai_maturity,
        "overall_score": overall_score,
        "consent_anonymous_training": consent_anonymous_training,
        "consent_contact_expert": consent_contact_expert,
        "follow_up_answers": follow_up_answers,
    }
    
    # Enqueue a JSON string of the message
    try:
        await enqueue_task("crm_enrichment", json.dumps(msg))
        logger.info("Enqueued readiness enrichment for %s", readiness_id)
    except Exception as e:
        logger.error("Failed to enqueue enrichment task for %s: %s", readiness_id, e, exc_info=True)
