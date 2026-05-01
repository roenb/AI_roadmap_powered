import os
import json
import httpx
from typing import Dict, Any, List, Optional
import asyncio

from ..utils.logging import logger

# --- Configuration from Pod Environment ---

LLM_INTERNAL_URL = os.getenv("LLM_INTERNAL_URL")
LLM_FORCE_INTERNAL = os.getenv("LLM_FORCE_INTERNAL", "true").lower() == "true"
DEFAULT_MODEL_NAME = os.getenv("DEFAULT_MODEL_NAME")

# --- CRM HUB Configuration ---
# The AI Pod needs to securely call the central Gateway for background CRM tasks
CRM_HUB_INTERNAL_URL = os.getenv("GATEWAY_INTERNAL_URL", "http://gateway:8002")
POD_TO_CONTROL_TOKEN = os.getenv("POD_TO_CONTROL_TOKEN")


async def query_llm(prompt: str, override_url: Optional[str] = None, llm_auth_token: Optional[str] = None, llm_mode: Optional[str] = "internal") -> Dict[str, Any]:
	"""Queries the LLM engine based on configuration (internal or external)."""
	target_url = override_url or LLM_INTERNAL_URL
	auth_token = llm_auth_token
	model = DEFAULT_MODEL_NAME or "llama3.2:1b"

	if not target_url:
		logger.error("LLM target URL not configured.")
		return {"error": "LLM endpoint not configured"}

	# Prepare the payload for Ollama/OpenAI API compatibility
	payload = {
		"model": model,
		"prompt": prompt,
		"stream": False,
		"options": {"temperature": 0.4},
	}

	headers = {"Content-Type": "application/json"}
	if auth_token:
		headers["Authorization"] = f"Bearer {auth_token}"

	try:
		async with httpx.AsyncClient(timeout=30.0) as client:
			response = await client.post(target_url, json=payload, headers=headers)
			response.raise_for_status()
			
			# FIX: Basic response structure handling for Ollama/OpenAI API
			data = response.json()
			if data.get("done") is True or data.get("id") or data.get("choices"):
				logger.info("LLM query succeeded.")
				return data
			return {"error": "Invalid LLM response structure", "details": data}

	except httpx.HTTPStatusError as e:
		logger.error(f"LLM API error (HTTP {e.response.status_code}): {e.response.text}")
		return {"error": f"LLM API failed: {e.response.status_code}"}
	except Exception as e:
		logger.error(f"LLM request failed: {e}")
		return {"error": f"LLM request failed: {e}"}


async def trigger_crm_lead_enrichment(user_id: str, final_report: Dict[str, Any], original_data: Dict[str, Any]) -> None:
	"""CRITICAL FIX: Pushes the final report data to the Central Gateway Hub for background CRM/LLM processing."""

	if not POD_TO_CONTROL_TOKEN:
		logger.error("Cannot trigger CRM enrichment: POD_TO_CONTROL_TOKEN is missing.")
		return

	# The readiness report itself acts as the sourceData for the enrichment pipeline.
	payload = {
		"triggerTopic": "ai_readiness_complete",
		"sourceModule": "Leads",
		"sourceRecordId": user_id, # Assumes user_id is the lead ID after initial auth
		"sourceData": final_report,
	}

	# The Gateway exposes an endpoint to enqueue jobs for the central LLM/CRM worker.
	enrichment_url = f"{CRM_HUB_INTERNAL_URL.rstrip('/')}/api/pipeline-hub/enqueue-job"

	headers = {
		"Authorization": f"Bearer {POD_TO_CONTROL_TOKEN}",
		"Content-Type": "application/json",
	}

	try:
		async with httpx.AsyncClient(timeout=10.0) as client:
			response = await client.post(enrichment_url, json=payload, headers=headers)
			response.raise_for_status()
			logger.info(f"Successfully enqueued CRM enrichment job to Hub: {response.status_code}")
	except httpx.HTTPStatusError as e:
		logger.error(f"Failed to enqueue CRM job to Hub (HTTP {e.response.status_code}): {e.response.text}")
	except Exception as e:
		logger.error(f"Unexpected error enqueuing CRM job: {e}")
