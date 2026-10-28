from pydantic import EmailStr, Field, field_validator
from app.schemas.common import BaseSchema
from app.schemas.user import UserResponse


class TokenRequest(BaseSchema):
    token: str = Field(...)


class TokenResponse(BaseSchema):
    valid: bool = Field(...)
    uid: str = Field(...)


class ParentCredentials(BaseSchema):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class ParentRegisterRequest(ParentCredentials):
    parent_consent: bool = Field(...)
    legal_rep_consent: bool = Field(...)
    journal_consent: bool = False

    @field_validator("parent_consent")
    @classmethod
    def validate_parent_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Необходимо согласие на обработку персональных данных")
        return v

    @field_validator("legal_rep_consent")
    @classmethod
    def validate_legal_rep_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError(
                "Необходимо согласие законного представителя на обработку "
                "персональных данных ребёнка"
            )
        return v


class ParentAuthResponse(BaseSchema):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class LoginResponse(BaseSchema):
    user: UserResponse
    token_valid: bool


class AuthErrorResponse(BaseSchema):
    detail: str
    code: str = Field(
        ..., description="Error code (invalid_token, expired_token, etc.)"
    )
