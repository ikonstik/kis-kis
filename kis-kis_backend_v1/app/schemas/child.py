from uuid import UUID
from datetime import datetime
from typing import Optional
from pydantic import Field, field_validator
from app.schemas.common import BaseSchema


class ChildCreate(BaseSchema):
    name: str = Field(..., min_length=1, max_length=100)
    grade: Optional[int] = Field(None, ge=1, le=11)
    avatar_type: str = Field(default="fox", pattern="^(fox|bear|owl|cat|dog)$")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Name cannot be empty or whitespace")
        return v.strip()


class ChildUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    grade: Optional[int] = Field(None, ge=1, le=11)
    avatar_type: Optional[str] = Field(None, pattern="^(fox|bear|owl|cat|dog)$")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError("Name cannot be empty or whitespace")
        return v.strip() if v else v


class ChildResponse(ChildCreate):
    id: UUID = Field(...)
    parent_id: UUID = Field(...)
    created_at: datetime = Field(...)


class ChildListResponse(BaseSchema):
    children: list[ChildResponse]
    total: int
