import requests
import json
import logging
import os
from datetime import datetime
from typing import Dict, Any
from apscheduler.schedulers.blocking import BlockingScheduler

# Configure logging
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO").upper())
logger = logging.getLogger(__name__)

# Configuration
GATEWAY_API_URL = os.getenv("GATEWAY_API_URL", "http://gateway:8002")
INTERNAL_AUTH_TOKEN = os.getenv("INTERNAL_CRON_TOKEN", "insecure-default-token-must-be-changed-in-prod")

# Mock data for external API feeds (Must be replaced by actual API calls in production)
def fetch_jobs_pikr_data() -> Dict[str, Any]:
    """Simulates fetching and transforming data from external labor APIs."""
    logger.info("Simulating fetch from external labor APIs.")
    now = datetime.now().isoformat()
    
    # The structure must match the LaborStatsResponse model in gateway/app/routes/labor.py
    return {
        "ai_job_postings_yoy": {"metric_key": "ai_job_postings_yoy", "metric_value": "+62%", "source": "LinkedIn Economic Graph Q4 2025", "last_updated": now},
        "median_ai_salary": {"metric_key": "median_ai_salary", "metric_value": "$165,000", "source": "Veritone AI Index 2025", "last_updated": now},
        "fastest_growing_role": {"metric_key": "fastest_growing_role", "metric_value": "Prompt Engineer", "source": "PwC AI Jobs Barometer", "last_updated": now},
        "total_ai_jobs_q4": {"metric_key": "total_ai_jobs_q4", "metric_value": "45,000+", "source": "Lightcast Data 2025", "last_updated": now}
    }

def update_gateway_insights():
    """Fetches new data and pushes it to the Gateway's internal update endpoint."""
    logger.info("Running scheduled labor data update.")
    try:
        data = fetch_jobs_pikr_data()
        
        response = requests.post(
            f"{GATEWAY_API_URL.rstrip('/')}/api/labor/update",
            headers={
                "Authorization": f"Bearer {INTERNAL_AUTH_TOKEN}",
                "Content-Type": "application/json"
            },
            json=data,
            timeout=30
        )
        response.raise_for_status()
        logger.info(f"Successfully pushed labor data to Gateway. Status: {response.status_code}")
        
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP Error pushing data: {e}. Gateway returned: {e.response.text}")
    except Exception as e:
        logger.error(f"General Error during labor data update: {e}")

if __name__ == '__main__':
    logger.info(f"Labor Data Update Cron Job started. Gateway URL: {GATEWAY_API_URL}")
    # Use BlockingScheduler for simplicity in a dedicated Cron Pod
    scheduler = BlockingScheduler()
    
    # Schedule job to run daily at 3:00 AM UTC
    # In production, use a more reliable scheduler like Kubernetes CronJob or dedicated orchestration service
    scheduler.add_job(update_gateway_insights, 'cron', hour=3, minute=0, timezone='UTC', misfire_grace_time=600)
    
    # Run immediately on startup for cache priming
    scheduler.add_job(update_gateway_insights, 'date', run_date=datetime.now())

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        pass
