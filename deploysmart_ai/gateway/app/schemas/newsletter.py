from pydantic import BaseModel, EmailStr, Field
from datetime import datetime

class NewsletterSubscription(BaseModel):
    email: EmailStr
    persona_summary: str
    scheduled_for: datetime
    created_at: datetime = Field(default_factory=datetime.utcnow)