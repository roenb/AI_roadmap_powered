from fastapi import APIRouter, Depends, HTTPException, Request
from ...services.session_resolver import SessionResolver
from ...services.pod_launcher import PodLauncher

router = APIRouter(prefix="/pod", tags=["orchestration"])

@router.post("/allocate")
async def allocate_pod(request: Request, user_id: str = None):
    """
    Validates eligibility via SessionResolver before triggering GPU fleet allocation.
    """
    context = await SessionResolver.resolve_session(user_id)
    
    if not context["pod_eligible"]:
        raise HTTPException(status_code=403, detail=f"Access Denied: {context['reason']}")
    
    pod_url = await PodLauncher.spawn_instance(user_id)
    return {"status": "allocated", "pod_url": pod_url, "tier": context["tier"]}