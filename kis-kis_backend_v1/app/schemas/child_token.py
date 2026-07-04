from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema


class ChildTokenResponse(BaseSchema):
    access_token: str = Field(...)
    token_type: str = Field(default="Bearer")
    child_id: UUID = Field(...)
    expires_in: int = Field(..., description="Token lifetime in seconds")
