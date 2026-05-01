from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class AIPodSession(BaseModel):
    session_id: str
    user_id: Optional[str] = None
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    tokens_used: int = 0
    status: str = Field(default="running")