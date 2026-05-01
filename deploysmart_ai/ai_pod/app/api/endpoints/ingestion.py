from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from ...models.lead_vector import LeadVector
from ...services.entropy_engine import EntropyService
# from ...dependencies import get_db # Assuming standard FastAPI dependency

router = APIRouter()

# --- SCHEMAS ---
class ProfilePayload(BaseModel):
    device_id: str
    current_role: str
    industry: str
    top_skills: List[str]
    email: Optional[str] = None
    raw_json_dump: Optional[dict] = None

class AnalysisResponse(BaseModel):
    status: str
    physics: dict
    lead_id: str

# --- ENDPOINTS ---

@router.post("/ingest/vector", response_model=AnalysisResponse)
async def ingest_lead_vector(payload: ProfilePayload, background_tasks: BackgroundTasks):
    # 1. RUN PHYSICS ENGINE
    physics_state = EntropyService.calculate_state(
        role=payload.current_role, 
        industry=payload.industry, 
        skills=payload.top_skills
    )

    # 2. PERSIST TO DB (Mocking DB session for patch context)
    # In prod: db.add(new_lead); db.commit()
    print(f"[DB] Saving Shadow Profile for Device: {payload.device_id}")
    print(f"[DB] Computed Physics: {physics_state}")

    # 3. TRIGGER CRM SYNC (Background Task)
    # If we have an email, we push to HubSpot/Salesforce immediately.
    if payload.email:
        background_tasks.add_task(mock_crm_push, payload.email, physics_state)

    return {
        "status": "processed",
        "lead_id": f"shadow_{payload.device_id}",
        "physics": physics_state
    }

def mock_crm_push(email, stats):
    print(f"[CRM] Pushing {email} with Risk Score: {stats['velocity']}")