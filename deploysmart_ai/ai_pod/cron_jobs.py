import os
import json
import httpx
import logging
from datetime import datetime, timedelta, timezone
from sqlalchemy import create_engine, text
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.utils.logging import logger
from app.dependencies.redis_client import get_redis as get_redis_client

# --- Configuration ---
DATABASE_URL = os.getenv('DB_URL', 'sqlite:///history.db')
engine = create_engine(DATABASE_URL)

SESSION_TTL_MINUTES = int(os.getenv("SESSION_TTL_MINUTES", "120"))
GATEWAY_INTERNAL_URL = os.getenv("GATEWAY_INTERNAL_URL", "http://gateway:8002/api/session/end")


# --- Core Job: Check Redis for expired sessions (TTL Enforcement) ---
async def check_for_expired_sessions():
    """Checks Redis for expired active sessions and triggers termination (Layer 1 TTL Enforcement)."""
    logger.info("Cron: Running session expiration check.")

    try:
        rdb = get_redis_client()
        active_session_keys = await rdb.keys("active_session:*")

        terminated_count = 0

        for key in active_session_keys:
            session_data_raw = await rdb.get(key)
            if not session_data_raw:
                continue

            try:
                session_data = json.loads(session_data_raw)
            except json.JSONDecodeError:
                logger.error(f"Cron: Invalid JSON in Redis key {key}. Deleting.")
                await rdb.delete(key)
                continue

            expiry_time_str = session_data.get('expires_at')
            is_expired = False

            if expiry_time_str:
                try:
                    expiry_time = datetime.fromisoformat(expiry_time_str)
                    if expiry_time.tzinfo is None:
                        expiry_time = expiry_time.replace(tzinfo=timezone.utc)

                    if datetime.now(timezone.utc) > expiry_time:
                        is_expired = True
                except ValueError:
                    logger.error(f"Cron: Invalid expiry time format for session {key}. Deleting key.")
                    await rdb.delete(key)
                    continue

            if is_expired:
                session_id = key.split(":")[-1]
                logger.info(f"Cron: Session {session_id} expired. Triggering teardown.")

                try:
                    async with httpx.AsyncClient(timeout=5.0) as client:
                        response = await client.post(
                            GATEWAY_INTERNAL_URL,
                            json={"session_id": session_id},
                        )
                        response.raise_for_status()
                        logger.info(f"Cron: Teardown request successful for {session_id}. Pod cleanup queued.")
                except httpx.HTTPStatusError as e:
                    logger.warning(f"Cron: HTTP warning during teardown of {session_id}: {e.response.status_code}. Deleting key.")
                except Exception as e:
                    logger.error(f"Cron: Unexpected error during teardown request of {session_id}: {e}")

                # Delete the Redis key as a backup
                await rdb.delete(key)
                terminated_count += 1

        logger.info(f"Cron: Finished session check. Terminated {terminated_count} sessions.")

    except Exception as e:
        logger.exception(f"Cron: Error during session expiration check: {str(e)}")


# --- Secondary Job: Purge old records from DB ---
def purge_old_history():
    """Purges history data older than retention_period (90 days)."""
    try:
        retention_period = 90  # days
        cutoff_date = datetime.now() - timedelta(days=retention_period)

        with engine.connect() as conn:
            conn.execute(
                text('DELETE FROM readiness_scores WHERE timestamp < :cutoff'),
                {'cutoff': cutoff_date.isoformat()}
            )
            conn.execute(
                text('DELETE FROM roadmaps WHERE timestamp < :cutoff'),
                {'cutoff': cutoff_date.isoformat()}
            )
            conn.commit()

        logger.info(f'Cron: Purged readiness/roadmap entries older than {retention_period} days.')

    except Exception as e:
        logger.exception(f'Cron: Error purging history: {str(e)}')


# --- Cron Scheduler Setup ---
def setup_cron_jobs():
    scheduler = AsyncIOScheduler()

    # Run purge_old_history every 60 minutes
    @scheduler.scheduled_job('interval', minutes=60)
    async def periodic_history_purge():
        logger.info("Cron: Running periodic history purge job.")
        purge_old_history()

    # Run session expiration check every 5 minutes
    @scheduler.scheduled_job('interval', minutes=5)
    async def session_cleanup_job():
        await check_for_expired_sessions()

    scheduler.start()
    logger.info("Cron jobs initialized and started.")
