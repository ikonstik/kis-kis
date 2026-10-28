from uuid import UUID
from datetime import datetime
from pydantic import Field, EmailStr
from app.schemas.common import BaseSchema
from typing import Optional


class UserCreate(BaseSchema):
    email: EmailStr = Field(...)
    password: str = Field(..., min_length=6, max_length=128)


class UserUpdate(BaseSchema):
    email: Optional[EmailStr] = Field(None)
    password: Optional[str] = Field(None, min_length=6, max_length=128)
    current_password: Optional[str] = Field(None, max_length=128)


class ConsentFactResponse(BaseSchema):
    consent_type: str
    child_id: Optional[UUID] = None
    granted: bool
    decided_at: datetime
    granted_at: Optional[datetime] = None
    withdrawn_at: Optional[datetime] = None
    text_version: str
    text_title: str


class UserResponse(BaseSchema):
    id: UUID = Field(...)
    email: EmailStr = Field(...)
    created_at: datetime = Field(...)
    processing_restricted: bool = False
    parent_consent: bool = True
    parent_consent_at: Optional[datetime] = None
    legal_rep_consent: bool = False
    legal_rep_consent_at: Optional[datetime] = None
    journal_consent: bool = False
    journal_consent_at: Optional[datetime] = None
    consents: list[ConsentFactResponse] = Field(default_factory=list)
