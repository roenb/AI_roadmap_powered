from fastapi import APIRouter
from app.services.session_registry import SessionRegistry

router = APIRouter(prefix="/admin/ai-pod", tags=["admin-ai-pod"])

_registry = SessionRegistry()

@router.get("/sessions")
def list_sessions():
    return _registry.all_sessions()