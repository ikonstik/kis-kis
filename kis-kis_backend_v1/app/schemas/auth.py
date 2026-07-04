from pydantic import Field
from app.schemas.common import BaseSchema
from app.schemas.user import UserResponse


class TokenRequest(BaseSchema):
    token: str = Field(...)


class TokenResponse(BaseSchema):
    valid: bool = Field(...)
    uid: str = Field(...)


class LoginResponse(BaseSchema):
    user: UserResponse
    token_valid: bool


class AuthErrorResponse(BaseSchema):
    detail: str
    code: str = Field(
        ..., description="Error code (invalid_token, expired_token, etc.)"
    )
