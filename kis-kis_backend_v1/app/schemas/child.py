from uuid import UUID
from datetime import datetime
from typing import Literal, Optional
from pydantic import Field, field_validator
from app.schemas.common import BaseSchema

ContentFilterMode = Literal["none", "school", "custom"]


class ChildCreate(BaseSchema):
    name: str = Field(..., min_length=1, max_length=100)
    grade: Optional[int] = Field(None, ge=1, le=11)
    avatar_type: str = Field(default="fox", pattern="^(fox|bear|owl|cat|dog)$")
    content_filter_mode: ContentFilterMode = Field(default="school")
    custom_content_rule: Optional[str] = Field(None, max_length=1000)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Name cannot be empty or whitespace")
        return v.strip()

    @field_validator("custom_content_rule")
    @classmethod
    def validate_custom_content_rule(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v and v.strip() else None


class ChildUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    grade: Optional[int] = Field(None, ge=1, le=11)
    avatar_type: Optional[str] = Field(None, pattern="^(fox|bear|owl|cat|dog)$")
    content_filter_mode: Optional[ContentFilterMode] = Field(None)
    custom_content_rule: Optional[str] = Field(None, max_length=1000)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v.strip():
            raise ValueError("Name cannot be empty or whitespace")
        return v.strip() if v else v

    @field_validator("custom_content_rule")
    @classmethod
    def validate_custom_content_rule(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v and v.strip() else None


class ChildResponse(ChildCreate):
    id: UUID = Field(...)
    parent_id: UUID = Field(...)
    created_at: datetime = Field(...)
    stars_earned: int = Field(default=0, ge=0)


class ChildListResponse(BaseSchema):
    children: list[ChildResponse]
    total: int
