import asyncio
import logging
import json
from typing import Dict, Any, List
import redis

from app.dependencies.redis_client import get_redis_client
from app.utils.llm import get_ai_pod_client

logger = logging.getLogger(__name__)

# NOTE: This list should dynamically fetch the user's saved jobs from the DB.
# For production readiness without DB access, we use a placeholder list of top jobs.
DEFAULT_JOBS_TO_REGENERATE = [
    {"job_title": "Software Developer", "severity": "baseline"},
    {"job_title": "Accountant", "severity": "powerLaw"},
    {"job_title": "AI Ethicist", "severity": "conservative"},
]

async def regenerate_user_forecasts(user_id: str, survey_data: Dict[str, Any]):
    """Asynchronously regenerate all primary forecasts for a user post-survey submission."""
    logger.info(f"Starting background forecast regeneration for user: {user_id}")
    redis_client = get_redis_client()
    ai_pod_client = get_ai_pod_client()
    
    # In a real system, fetch user's saved jobs and preferences from PostgreSQL here.
    jobs_to_regenerate = DEFAULT_JOBS_TO_REGENERATE

    tasks = []
    for job_config in jobs_to_regenerate:
        job = job_config["job_title"]
        severity = job_config["severity"]
        
        async def generate_and_cache(j, s):
            try:
                # 1. Generate new personalized content via LLM Pod
                personalized_result = await ai_pod_client.generate_personalized_forecast(
                    job_title=j, 
                    severity=s, 
                    user_id=user_id, 
                    survey_data=survey_data
                )
                
                if personalized_result and personalized_result.get("timeline"):
                    # 2. Compile and cache the final result into Redis
                    cache_key = f"forecast:{user_id}:{j}:{s}"
                    
                    # The main API endpoint will merge the stats. We cache the LLM generated timeline here.
                    cache_payload = {"timeline": personalized_result["timeline"], "source": "llm_generated_async", "personalized": True}
                    redis_client.setex(cache_key, 3600, json.dumps(cache_payload))
                    logger.info(f"Successfully generated and cached forecast for user {user_id}: {j}/{s}")
                else:
                    logger.warning(f"LLM failed to return timeline for user {user_id}: {j}/{s}")
            except Exception as e:
                logger.error(f"Critical error during background generation for {j}/{s}: {e}")

        tasks.append(generate_and_cache(job, severity))

    # Run tasks concurrently
    await asyncio.gather(*tasks)
    logger.info(f"Background forecast regeneration completed for user: {user_id}")
