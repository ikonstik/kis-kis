from uuid import UUID
from datetime import datetime
from pydantic import Field, EmailStr
from app.schemas.common import BaseSchema
from typing import Optional


class UserCreate(BaseSchema): # не используется, проверить необходимость
    email: EmailStr = Field(...)
    firebase_uid: str = Field(...)


class UserUpdate(BaseSchema):
    email: Optional[EmailStr] = Field(None)


class UserResponse(BaseSchema):
    id: UUID = Field(...)
    email: EmailStr = Field(...)
    firebase_uid: str = Field(...)
    created_at: datetime = Field(...)


class FirebaseUserData(BaseSchema):
    uid: str = Field(..., description="Firebase user ID")
    email: Optional[str] = Field(None, description="User email")
    email_verified: bool = Field(False, description="Whether email is verified")
    name: Optional[str] = Field(None, description="User display name")
    phone_number: Optional[str] = Field(None, description="User phone number")
    picture: Optional[str] = Field(None, description="User profile picture URL")
