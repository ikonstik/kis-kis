from uuid import UUID
from typing import Optional, List
from pydantic import Field
from app.schemas.common import BaseSchema


class ChatRequest(BaseSchema):
    child_id: UUID = Field(...)
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[UUID] = Field(None)
    session_title: Optional[str] = Field(None, max_length=200)


class ChatResponse(BaseSchema):
    reply: str = Field(...)
    model_used: str = Field(...)
    session_id: UUID = Field(...)
    tokens_used: Optional[int] = Field(None)
    processing_time_ms: Optional[int] = Field(None)
    attempts: Optional[int] = Field(None)
    can_skip: Optional[bool] = Field(None)
    task_position: Optional[int] = Field(None)
    tasks_total: Optional[int] = Field(None)


class StreamChunk(BaseSchema):
    content: str = Field(default="")
    done: bool = Field(False)
    session_id: Optional[UUID] = Field(None)
    tokens_used: Optional[int] = Field(None)
    model_used: Optional[str] = Field(None)
    error: Optional[str] = Field(None)
    session_title: Optional[str] = Field(None, max_length=200)
    parent_summary: Optional[str] = Field(None, max_length=4000)
    safety_notes: Optional[str] = Field(None, max_length=2000)
    stars_earned: Optional[int] = Field(None)
    attempts: Optional[int] = Field(None)
    can_skip: Optional[bool] = Field(None)
    task_position: Optional[int] = Field(None)
    tasks_total: Optional[int] = Field(None)


class LLMRequest(BaseSchema):
    messages: List[dict] = Field(...)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=2048, ge=1, le=8192)


class LLMResponse(BaseSchema):
    content: str = Field(...)
    model: str = Field(...)
    tokens_used: Optional[int] = Field(None)
    finish_reason: Optional[str] = Field(None)
