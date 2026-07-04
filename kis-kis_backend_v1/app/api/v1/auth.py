from fastapi import APIRouter, Depends, HTTPException, Request, status
from app.api.dependencies import get_current_user, get_auth_service
from app.config import settings
from app.core.rate_limit import limiter
from app.schemas.user import FirebaseUserData, UserResponse
from app.schemas.auth import TokenResponse
from app.services.auth import AuthService
from app.core.exceptions import DatabaseError

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/me", response_model=UserResponse)
@limiter.limit(settings.auth_rate_limit)
async def get_or_create_user(
    request: Request,
    firebase_user: dict = Depends(get_current_user),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    firebase_data = FirebaseUserData(
        uid=firebase_user.get("uid"),
        email=firebase_user.get("email"),
        email_verified=firebase_user.get("email_verified", False),
        name=firebase_user.get("name"),
        phone_number=firebase_user.get("phone_number"),
        picture=firebase_user.get("picture"),
    )

    try:
        user = await auth_service.authenticate_or_create(firebase_data)
        return user
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/verify", response_model=TokenResponse)
@limiter.limit(settings.auth_rate_limit)
async def verify_token(
    request: Request,
    firebase_user: dict = Depends(get_current_user),
) -> TokenResponse:
    return TokenResponse(
        valid=True,
        uid=firebase_user.get("uid"),
    )
