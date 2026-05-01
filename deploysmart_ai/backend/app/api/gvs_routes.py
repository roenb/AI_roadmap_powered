from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from ..db import get_db
from ..services.session_resolver import SessionResolver
from ..services.pod_launcher import PodLauncher

router = APIRouter(prefix="/api/gvs", tags=["GVS"])

@router.post("/submit-survey")
async def submit_survey(payload: dict, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Orchestrates the Lead-Gen to AI Pod handover.
    Runs the 15% lottery and triggers background pod allocation.
    """
    email = payload.get("email")
    
    # 1. Determine Pod Eligibility (Lottery Logic)
    resolver_context = await SessionResolver.resolve_session(email=email)
    
    # 2. Trigger Pod Allocation in background if eligible
    pod_status = "none"
    if resolver_context["pod_eligible"]:
        background_tasks.add_task(PodLauncher.spawn_instance, email)
        pod_status = "allocating"

    return {
        "status": "success",
        "pod_status": pod_status,
        "user_context": {"email": email, "tier": resolver_context["tier"]}
    }