from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import Field
from app.schemas.common import BaseSchema


class MessageBase(BaseSchema):
    content: str = Field(..., min_length=1, max_length=10000)
    role: str = Field(..., pattern="^(user|assistant)$")
    model_used: str = Field(default="gigachat")
    tokens_used: Optional[int] = Field(None, ge=0)


class MessageCreate(BaseSchema):
    content: str = Field(..., min_length=1, max_length=10000)


class MessageResponse(MessageBase):
    id: UUID = Field(...)
    chat_session_id: UUID = Field(...)
    created_at: datetime = Field(...)


class MessageListResponse(BaseSchema):
    messages: list[MessageResponse]
    total: int
    session_id: UUID
    session_title: str
    limit: int
    has_more: bool = Field(
        default=False,
        description="True if older messages exist before this page",
    )
    next_before_id: Optional[UUID] = Field(
        None,
        description="Pass as before_id to load the previous page",
    )
