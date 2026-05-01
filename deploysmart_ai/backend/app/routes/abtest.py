from fastapi import APIRouter, Request, Depends, JSONResponse
from ..rate_limit import limiter
from ..utils.logging import logger
from ..db import get_session
from ..schemas.gvs import AbTestLogEntry
from ..db.gvs_models import AbTestLog
from sqlmodel import Session

router = APIRouter()

@router.post("/abtest/log")
@limiter.limit("100/hour") # High limit for anonymous click/view logging
async def log_abtest_event(entry: AbTestLogEntry, request: Request):
    """Logs an A/B test event (view, click, etc.) to the database."""
    
    ip_address = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")
    
    log_entry = AbTestLog(
        test_id=entry.test_id,
        variant=entry.variant,
        action=entry.action,
        session_id=entry.session_key,
        ip_address=ip_address,
        user_agent=user_agent
    )
    
    session = None
    try:
        session = next(get_session())
        session.add(log_entry)
        session.commit()
        # No refresh/return is needed; this is a fire-and-forget log
        return {"status": "ok", "test_id": entry.test_id}
    except Exception as e:
        logger.error("abtest_log_failed", extra={"error": str(e), "test_id": entry.test_id})
        # Always fail open/silent for analytics logs
        return JSONResponse({"status": "warning", "message": "Analytics logging failed."}, status_code=202)
    finally:
        if session:
            try:
                session.close()
            except: 
                pass
