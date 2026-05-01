"""
Gateway Fabric Executor

Responsible for orchestrating logical pipelines from the gateway layer.
This is NOT an LLM implementation — it routes, simulates, or delegates execution.

Design goals:
- Async-first
- Deterministic pipeline names
- Easy backend delegation later
- Cost / token hooks ready
"""

from typing import Dict, Any
import time
import uuid


# ----------------------------
# Pipeline Registry (DEV)
# ----------------------------

PIPELINE_REGISTRY = {
    "LLM_FORECAST_MASTER": {
        "type": "forecast",
        "ai_enabled": True,
        "description": "Primary AI-driven forecast storytelling pipeline",
    },
    "NEWSLETTER_A_PIPELINE": {
        "type": "newsletter",
        "ai_enabled": False,
    },
    "NEWSLETTER_B_PIPELINE": {
        "type": "newsletter",
        "ai_enabled": False,
    },
}


# ----------------------------
# Executor
# ----------------------------

async def execute_pipeline(pipeline_name: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute a named pipeline with context.

    In DEV:
    - Simulates execution
    - Returns structured response
    - Enables real-time UI feedback

    In PROD:
    - Can delegate to backend fabric service
    """

    if pipeline_name not in PIPELINE_REGISTRY:
        raise ValueError(f"Unknown pipeline: {pipeline_name}")

    pipeline = PIPELINE_REGISTRY[pipeline_name]

    execution_id = str(uuid.uuid4())
    started_at = time.time()

    # ----------------------------
    # Simulated execution logic
    # ----------------------------

    # Example token usage (simulated)
    tokens_used = 0
    narrative = None

    if pipeline["ai_enabled"]:
        tokens_used = 1200
        narrative = _generate_mock_story(context)
    else:
        narrative = {
            "message": "Non-AI pipeline executed successfully",
            "input": context,
        }

    duration_ms = int((time.time() - started_at) * 1000)

    # ----------------------------
    # Structured response
    # ----------------------------

    return {
        "execution_id": execution_id,
        "pipeline": pipeline_name,
        "type": pipeline["type"],
        "ai_enabled": pipeline["ai_enabled"],
        "tokens_used": tokens_used,
        "duration_ms": duration_ms,
        "result": narrative,
        "status": "completed",
    }


# ----------------------------
# Helpers
# ----------------------------

def _generate_mock_story(context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Mock AI storytelling response for forecast page + surveys.
    """

    user = context.get("user_id", "anonymous")
    horizon = context.get("horizon", "12 months")
    topic = context.get("topic", "AI readiness")

    return {
        "headline": f"Your {horizon} outlook on {topic}",
        "story": (
            f"Based on current signals, {user}'s organization shows strong momentum "
            f"but faces execution risk in the next {horizon}. Strategic AI investment "
            f"and workforce alignment will materially improve outcomes."
        ),
        "confidence": 0.81,
        "recommendations": [
            "Increase AI experimentation velocity",
            "Address AI pod capacity constraints",
            "Align leadership around roadmap execution",
        ],
    }
