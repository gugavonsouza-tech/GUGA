from pydantic import BaseModel
from typing import Optional

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserCreate(BaseModel):
    username: str
    email: Optional[str]
    password: str

class UserOut(BaseModel):
    id: int
    username: str
    email: Optional[str]

class FollowIn(BaseModel):
    mangadex_id: str
    title: Optional[str]

class DeviceIn(BaseModel):
    fcm_token: str
    platform: Optional[str]
