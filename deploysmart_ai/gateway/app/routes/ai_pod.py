from fastapi import APIRouter, HTTPException
from gateway.app.schemas.ai_pod_session import AIPodSession

router = APIRouter(prefix="/ai-pod", tags=["ai-pod"])

SESSION_STORE = {}

@router.post("/start")
def start_session(session: AIPodSession):
    SESSION_STORE[session.session_id] = session
    return session

@router.post("/complete/{session_id}")
def complete_session(session_id: str, tokens_used: int):
    if session_id not in SESSION_STORE:
        raise HTTPException(status_code=404, detail="Session not found")
    session = SESSION_STORE[session_id]
    session.tokens_used += tokens_used
    session.status = "completed"
    SESSION_STORE[session_id] = session
    return session