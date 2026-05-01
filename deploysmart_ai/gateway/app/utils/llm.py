import os
import logging
from typing import Optional, Dict, Any
import httpx

logger = logging.getLogger(__name__)

LLM_API_URL = os.getenv("LLM_API_URL")
LOCAL_AI_POD_BASE = os.getenv("LOCAL_AI_POD_BASE", "http://ai-pod:8002")

class AIPodClient:
    """Production client for interacting with the AI Pod service."""

    def __init__(self, base_url: str, timeout: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            headers={
                "User-Agent": "SmartTasks-Gateway/1.1",
                "Content-Type": "application/json"
            }
        )

    async def generate_personalized_forecast(self, job_title: str, severity: str, user_id: str, survey_data: Dict[str, Any]) -> Dict[str, Any]:
        endpoint = "/ai-pod/generate-story"
        payload = {
            "user_id": user_id,
            "occupation": job_title,
            "severity_law": severity,
            "timeline_step_year": 2024,
            "previous_survey_signals": survey_data.get("signals", []),
            "raw_data_points": survey_data
        }

        try:
            logger.info(f"[AIPodClient] Requesting story for {user_id} - {job_title}")
            response = await self._client.post(endpoint, json=payload)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"[AIPodClient] AI Pod error: {e.response.status_code} - {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"[AIPodClient] Connection error: {str(e)}")
            raise

    async def close(self):
        await self._client.aclose()

_ai_pod_client: Optional[AIPodClient] = None

def get_ai_pod_url() -> str:
    return LLM_API_URL or LOCAL_AI_POD_BASE

def get_ai_pod_client() -> AIPodClient:
    global _ai_pod_client
    if _ai_pod_client is None:
        _ai_pod_client = AIPodClient(get_ai_pod_url())
    return _ai_pod_client
