from pydantic import BaseModel
from typing import Optional, Generic, TypeVar
from pydantic import Field

T = TypeVar("T")


class BaseSchema(BaseModel):
    class Config:
        from_attributes = True
        arbitrary_types_allowed = True


class PaginationParams(BaseModel):
    limit: int = Field(default=100, ge=1)
    offset: int = Field(default=0, ge=0)


class PaginatedResponse(BaseSchema, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int


class InfoMessageResponse(BaseSchema):
    message: str
    details: Optional[dict] = None


class ErrorResponse(BaseSchema):
    detail: str
    status_code: int
