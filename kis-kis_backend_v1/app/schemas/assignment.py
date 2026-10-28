from datetime import datetime
from typing import Literal, Optional
from uuid import UUID

from pydantic import Field, field_validator

from app.schemas.common import BaseSchema

AssignmentStatus = Literal["open", "completed"]
AssignmentTaskStatus = Literal["pending", "correct", "skipped"]


class AssignmentTaskDraft(BaseSchema):
    prompt: str = Field(..., min_length=1, max_length=2000)
    answer: str = Field(..., min_length=1, max_length=2000)

    @field_validator("prompt", "answer")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Поле не может быть пустым")
        return cleaned


class AssignmentSuggestRequest(BaseSchema):
    source_session_id: UUID = Field(...)
    rejected: list[AssignmentTaskDraft] = Field(default_factory=list)
    accepted: list[AssignmentTaskDraft] = Field(default_factory=list)


class AssignmentCandidateResponse(BaseSchema):
    prompt: str
    answer: str


class AssignmentSuggestResponse(BaseSchema):
    title: str
    candidates: list[AssignmentCandidateResponse] = Field(default_factory=list)


class AssignmentCreateRequest(BaseSchema):
    source_session_id: UUID = Field(...)
    title: Optional[str] = Field(None, max_length=200)
    tasks: list[AssignmentTaskDraft] = Field(..., min_length=3, max_length=3)


class AssignmentTaskResponse(BaseSchema):
    id: UUID
    position: int
    prompt: str
    status: AssignmentTaskStatus
    attempts: int = 0
    can_skip: bool = False
    child_answer: Optional[str] = None
    feedback: Optional[str] = None
    stars: int = 1
    answered_at: Optional[datetime] = None


class AssignmentResponse(BaseSchema):
    id: UUID
    child_id: UUID
    source_session_id: Optional[UUID] = None
    chat_session_id: UUID
    title: str
    parent_instructions: Optional[str] = None
    status: AssignmentStatus
    stars_awarded: int = 0
    stars_possible: int = 0
    tasks_total: int = 0
    tasks_correct: int = 0
    created_at: datetime
    completed_at: Optional[datetime] = None
    tasks: list[AssignmentTaskResponse] = Field(default_factory=list)


class AssignmentProgressResponse(BaseSchema):
    assignment_id: UUID
    session_id: UUID
    status: AssignmentStatus
    current_task: Optional[AssignmentTaskResponse] = None
    attempts: int = 0
    can_skip: bool = False
    task_position: Optional[int] = None
    tasks_total: int
    tasks_correct: int
    tasks_skipped: int
    stars_awarded: int


class AssignmentSkipRequest(BaseSchema):
    child_id: UUID


class AssignmentSkipResponse(BaseSchema):
    reply: str
    progress: AssignmentProgressResponse


class AssignmentListResponse(BaseSchema):
    assignments: list[AssignmentResponse]
    total: int
    stars_earned: int = 0
