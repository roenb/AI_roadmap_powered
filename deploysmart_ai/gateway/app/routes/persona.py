from fastapi import APIRouter, HTTPException
from app.schemas.persona import Persona

router = APIRouter(prefix="/persona", tags=["persona"])

PERSONA_STORE = {}

@router.post("/")
def save_persona(persona: Persona):
    key = persona.user_id or "anonymous"
    PERSONA_STORE[key] = persona
    return persona

@router.get("/{user_id}")
def get_persona(user_id: str):
    if user_id not in PERSONA_STORE:
        raise HTTPException(status_code=404, detail="Persona not found")
    return PERSONA_STORE[user_id]