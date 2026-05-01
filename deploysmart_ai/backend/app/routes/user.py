from fastapi import APIRouter, Depends
from ..schemas import user as user_schema
from ..models.user import User
from ..services.auth import get_current_user

router = APIRouter()

# FIX: Explicitly set response_model to the Pydantic schema
@router.get("/me", response_model=user_schema.User)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """
    Retrieves the current user's identity and AGI magnification status.
    """
    return current_user