from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TokenPayload(BaseModel):
    sub: str
    exp: int
    iat: int
    email: str
    role: str


class User(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    role: str = "user"
    full_name: Optional[str] = None
    is_active: bool = True