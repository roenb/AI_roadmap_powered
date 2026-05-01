from fastapi import APIRouter, BackgroundTasks, Header, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
from ..services.persistence import db
from ..utils.data_fabric import fabric_worker
import uuid

router = APIRouter()

class GvsSubmission(BaseModel):
    answers: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = {}

@router.post("/submit")
def submit_gvs_analysis(submission: GvsSubmission, background_tasks: BackgroundTasks, authorization: Optional[str] = Header(None)):
    """
    1. Receives Survey Data
    2. Calculates Risk (Mock/Fast)
    3. Persists to User Profile
    4. Enqueues Fabric Job (CRM Sync + AI Pod Analysis)
    """
    user_id = "guest"
    if authorization and authorization.startswith("Bearer "):
        user_id = authorization.split(" ")[1].replace("mock_token_", "")

    # 1. Calculate Risk (Simple Heuristic for Demo)
    # In a full system, this would call an AI Pod via RPC
    risk_score = 0
    for key, value in submission.answers.items():
        if "legacy" in str(value).lower(): risk_score += 15
        if "manual" in str(value).lower(): risk_score += 10
    
    final_score = min(95, 30 + risk_score)

    # 2. Persist Data
    analysis_record = {
        "gvs_score": final_score,
        "gvs_answers": submission.answers,
        "timestamp": str(db._load().get("meta", {}).get("time", "now"))
    }
    
    # If guest, we just return the score. If user, we save it.
    if user_id != "guest":
        db.upsert_user(user_id, {"latest_analysis": analysis_record})

    # 3. Trigger Data Fabric (The "Nervous System")
    # This pushes the data to the CRM and AI Pods asynchronously
    background_tasks.add_task(
        fabric_worker.process_pipeline, 
        event_type="gvs_submission", 
        payload={**submission.dict(), "user_id": user_id, "score": final_score}
    )

    return {
        "status": "success",
        "risk_score": final_score,
        "message": "Analysis complete. Fabric pipeline activated."
    }