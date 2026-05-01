from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from ..services.persistence import db

router = APIRouter()

class SubscriptionRequest(BaseModel):
    email: str
    source: str = "timeline_gateway"

@router.post("/subscribe")
def subscribe(req: SubscriptionRequest):
    is_new = db.subscribe_email(req.email, req.source)
    if is_new:
        return {"status": "success", "message": "Signal acquired. Welcome to the resistance."}
    return {"status": "success", "message": "Already actively subscribed."}

@router.post("/unsubscribe")
def unsubscribe(req: SubscriptionRequest):
    if db.unsubscribe_email(req.email):
        return {"status": "success", "message": "Signal terminated."}
    raise HTTPException(status_code=404, detail="Email not found")