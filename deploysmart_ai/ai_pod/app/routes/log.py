# ai_pod/app/routes/log.py
import logging
from fastapi import APIRouter, HTTPException, Request

# Correct logger setup: use __name__ for module-specific logging
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/log", tags=["Log"])


@router.post('/')
async def log_message(request: Request):
    """
    Endpoint to log messages from frontend or other services.
    Accepts JSON: {"level": "info|warn|error", "message": "text..."}
    """
    try:
        data = await request.json()
    except Exception as e:
        logger.error(f"Invalid JSON in log request: {str(e)}")
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    level = data.get('level', 'info').lower()
    message = data.get('message', '').strip()[:1000]  # Limit to 1000 chars for safety

    if not message:
        logger.warning("Empty message received in log endpoint")
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Route to the appropriate logging level
    if level == 'info':
        logger.info(message)
    elif level == 'warn' or level == 'warning':
        logger.warning(message)
    elif level == 'error' or level == 'err':
        logger.error(message)
    elif level == 'debug':
        logger.debug(message)
    else:
        logger.info(f"Unknown log level '{level}' - treating as info: {message}")
        logger.info(message)

    return {"status": "logged", "level": level}