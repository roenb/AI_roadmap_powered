from fastapi import APIRouter
from app.services.newsletter import subscribe, dispatch

router = APIRouter(prefix="/api/v1/newsletter", tags=["newsletter"])

@router.post("/subscribe")
async def newsletter_subscribe(payload: dict):
    return subscribe(payload)

@router.post("/dispatch")
async def newsletter_dispatch():
    return dispatch()