from fastapi import APIRouter, status, HTTPException
from fastapi.responses import JSONResponse
from ..schemas.story_output import StorytellingResponse, StoryInputData
from ..manifests.story_template import render_master_prompt
import json
import httpx
import os
import logging
from typing import Dict, Any
from pydantic import BaseModel, UUID4

router = APIRouter(prefix="/ai-pod", tags=["AI Story Generation"])
logger = logging.getLogger(__name__)

# ────────────────────────────────────────────────────────────────
# TEMPORARY INLINE SCHEMA (because gateway schemas are not copied into ai_pod)
# This avoids ModuleNotFoundError for gateway imports.
# Long-term: move to shared_schemas/deploysmart_ai_schemas/user.py as described earlier.
# ────────────────────────────────────────────────────────────────
class StoryGenerationContext(BaseModel):
    """Input context coming from the Gateway service.
    Copied here temporarily to make ai_pod self-contained.
    """
    user_id: UUID4
    occupation: str
    severity_law: str                     # e.g. 'high', 'medium', 'low'
    timeline_step_year: int               # e.g. 2026
    previous_survey_signals: Dict[str, Any] | None = None
    raw_data_points: Dict[str, Any] | None = None


# IMPORTANT: URL for your LLM Worker Fleet (Ollama or custom service)
LLM_WORKER_URL = os.environ.get("LLM_WORKER_URL", "http://localhost:11434/api/generate")
LLM_MODEL = os.environ.get("LLM_MODEL", "llama3.2:1b")
LLM_TIMEOUT = float(os.environ.get("LLM_TIMEOUT", 30.0))


async def call_llm_worker(prompt: str) -> Dict[str, Any]:
    """Calls the external LLM Worker Fleet with the structured prompt."""
    payload = {
        "model": LLM_MODEL,
        "prompt": prompt,
        "format": "json",
        "stream": False,
        "options": {
            "temperature": 0.7,
            "top_p": 0.9,
            "stop": [
                "```json",
                "```"
            ]
        },
    }

    try:
        # NOTE: Using synchronous request for simplicity in FastAPI endpoint,
        # should be AsyncClient in production
        response = httpx.post(
            LLM_WORKER_URL,
            json=payload,
            timeout=LLM_TIMEOUT
        )
        response.raise_for_status()

        # The Ollama-style API returns a JSON response structure containing the final output string
        # We need to extract and parse the final JSON string from the response.
        raw_response = response.json().get('response', response.text)

        # Attempt to parse the raw text as JSON
        # We MUST strip any LLM preamble/markdown markers (e.g., ```json ... ```)
        if raw_response.startswith("```json"):
            raw_response = raw_response.split("```json", 1)[1]
        if raw_response.endswith("```"):
            raw_response = raw_response.rsplit("```", 1)[0]

        # Final check for an empty string before attempting json.loads
        if not raw_response.strip():
            logger.error("LLM Worker returned empty or non-JSON content after stripping markers.")
            raise ValueError("Empty or non-parsable JSON returned by LLM worker.")

        return json.loads(raw_response)

    except httpx.HTTPStatusError as e:
        logger.error(f"LLM Worker HTTP error: {e.response.status_code} - {e.response.text}")
        raise HTTPException(
            status_code=e.response.status_code,
            detail="LLM Worker Fleet Unavailable or errored"
        )
    except Exception as e:
        logger.error(f"LLM Generation/Parsing error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to parse structured LLM output"
        )


@router.post("/generate-story", response_model=StorytellingResponse)
async def generate_personalized_story(context: StoryGenerationContext):
    """Endpoint called by the Gateway for AI-Pod eligible users."""

    # 1. Generate the structured prompt payload
    system_prompt = render_master_prompt(
        occupation=context.occupation,
        severity_law=context.severity_law,
        target_year=context.timeline_step_year,
        survey_signals=context.previous_survey_signals,
        raw_data=context.raw_data_points
    )

    # 2. Call the LLM Worker Fleet
    llm_output = await call_llm_worker(system_prompt)

    # 3. Validate and parse the output against the Pydantic schema
    try:
        # Ensure UUID in context is converted to string for logging/validation
        user_id_str = str(context.user_id)
        validated_story = StorytellingResponse.model_validate(llm_output)
        logger.info(f"AI-Pod content generated and validated for {user_id_str}.")
        return validated_story.model_dump()
    except Exception as e:
        logger.error(f"Pydantic validation failed for user {str(context.user_id)}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="LLM output structure invalid"
        )