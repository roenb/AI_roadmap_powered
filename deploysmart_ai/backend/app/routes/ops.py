from fastapi import APIRouter, Response
from sqlmodel import Session, text
from ..db.session import engine
import redis.asyncio as redis
from ..core.config import settings

router = APIRouter()

@router.get("/health/ready")
async def readiness_probe(response: Response):
    try:
        with Session(engine) as s: s.exec(text("SELECT 1"))
        r = redis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.close()
        return {"status": "ready"}
    except Exception:
        response.status_code = 503
        return {"status": "unhealthy"}