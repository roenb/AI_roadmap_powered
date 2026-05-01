from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime
from typing import Optional

class UserBase(BaseModel):
    email: EmailStr
    is_active: bool = True
    # Neural configuration visibility
    backprop_enabled: bool = True

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    created_at: datetime

    # Pydantic V2 way to enable ORM compatibility
    model_config = ConfigDict(from_attributes=True)