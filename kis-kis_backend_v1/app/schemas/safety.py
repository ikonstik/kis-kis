from datetime import datetime
from uuid import UUID

from app.schemas.common import BaseSchema


class SafetyEventResponse(BaseSchema):
    id: UUID
    child_id: UUID
    user_message: str
    matched_category: str
    source: str
    action: str
    created_at: datetime


class SafetyEventListResponse(BaseSchema):
    events: list[SafetyEventResponse]
    total: int
    limit: int
    offset: int
    has_more: bool
