from fastapi import APIRouter
from gateway.app.services.linkedin_ingest import normalize_linkedin_profile
from gateway.app.services.invite_generator import generate_linkedin_invite

router = APIRouter(prefix="/api/v1/invites", tags=["invites"])


@router.post("/linkedin")
async def create_linkedin_invite(payload: dict):
    profile = normalize_linkedin_profile(payload.get("profile", {}))
    user_context = payload.get("user", {})
    return await generate_linkedin_invite(profile, user_context)
