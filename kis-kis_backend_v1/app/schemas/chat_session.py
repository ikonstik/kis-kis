from uuid import UUID
from datetime import datetime
from typing import Literal, Optional
from pydantic import Field, field_validator
from app.schemas.common import BaseSchema


class ChatSessionCreate(BaseSchema):
    title: str = Field(default="New Chat", max_length=200)
    subject: Optional[str] = Field(None, max_length=100)
    parent_summary: Optional[str] = Field(None, max_length=4000)
    safety_notes: Optional[str] = Field(None, max_length=2000)
    is_active: bool = Field(default=True)
    kind: Literal["chat", "assignment"] = Field(default="chat")

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Validate session title."""
        if not v.strip():
            return "New Chat"
        return v.strip()


class ChatSessionUpdate(BaseSchema):
    title: Optional[str] = Field(None, max_length=200)
    subject: Optional[str] = Field(None, max_length=100)
    parent_summary: Optional[str] = Field(None, max_length=4000)
    safety_notes: Optional[str] = Field(None, max_length=2000)
    is_active: Optional[bool] = Field(None)


class ChatSessionResponse(ChatSessionCreate):
    id: UUID = Field(...)
    child_id: UUID = Field(...)
    created_at: datetime = Field(...)
    updated_at: datetime = Field(...)


class ChatSessionListResponse(BaseSchema):
    sessions: list[ChatSessionResponse]
    total: int
    limit: int
    offset: int
    has_more: bool = False
