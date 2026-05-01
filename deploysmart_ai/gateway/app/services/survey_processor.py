import logging
# FIX: Removed absolute 'gateway.app' prefix to stop container crash-loop
from .persona_confidence import compute_confidence

logger = logging.getLogger(__name__)

async def process_survey(user_id: str, payload: dict):
    """
    Processes incoming survey signals and generates confidence scores.
    Enterprise-ready implementation with relative imports.
    """
    logger.info(f"Processing survey for user: {user_id}")
    signals = payload.get("signals", {})
    
    # Compute confidence based on survey persona signals
    confidence_score = compute_confidence(signals)
    
    return {
        "status": "processed",
        "user_id": user_id,
        "confidence": confidence_score,
        "next_steps": ["generate_roadmap", "fetch_forecast"]
    }
