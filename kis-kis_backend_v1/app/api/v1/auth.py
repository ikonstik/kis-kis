from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.api.dependencies import get_auth_service, get_current_user_id
from app.config import settings
from app.core.exceptions import (
    ConsentRequiredError,
    DatabaseError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    UserNotFoundError,
)
from app.core.rate_limit import limiter
from app.schemas.auth import (
    ParentAuthResponse,
    ParentCredentials,
    ParentRegisterRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse, UserUpdate
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=ParentAuthResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit(settings.auth_rate_limit)
async def register(
    request: Request,
    body: ParentRegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> ParentAuthResponse:
    try:
        user, token, expires_in = await auth_service.register(
            body.email,
            body.password,
            body.parent_consent,
            body.legal_rep_consent,
            body.journal_consent,
        )
        return ParentAuthResponse(
            access_token=token,
            expires_in=expires_in,
            user=user,
        )
    except ConsentRequiredError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        ) from e
    except EmailAlreadyExistsError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.post("/login", response_model=ParentAuthResponse)
@limiter.limit(settings.auth_rate_limit)
async def login(
    request: Request,
    body: ParentCredentials,
    auth_service: AuthService = Depends(get_auth_service),
) -> ParentAuthResponse:
    try:
        user, token, expires_in = await auth_service.login(body.email, body.password)
        return ParentAuthResponse(
            access_token=token,
            expires_in=expires_in,
            user=user,
        )
    except InvalidCredentialsError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        ) from e
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.get("/me", response_model=UserResponse)
@limiter.limit(settings.auth_rate_limit)
async def get_me(
    request: Request,
    parent_id: UUID = Depends(get_current_user_id),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    try:
        return await auth_service.get_user_by_id(parent_id)
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        ) from e
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.get("/verify", response_model=TokenResponse)
@limiter.limit(settings.auth_rate_limit)
async def verify_token(
    request: Request,
    parent_id: UUID = Depends(get_current_user_id),
) -> TokenResponse:
    return TokenResponse(valid=True, uid=str(parent_id))


@router.patch("/me", response_model=UserResponse)
@limiter.limit(settings.auth_rate_limit)
async def update_me(
    request: Request,
    body: UserUpdate,
    parent_id: UUID = Depends(get_current_user_id),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    try:
        return await auth_service.update_user(parent_id, body)
    except InvalidCredentialsError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        ) from e
    except EmailAlreadyExistsError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        ) from e
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.post("/processing/restrict", response_model=UserResponse)
@limiter.limit(settings.auth_rate_limit)
async def restrict_processing(
    request: Request,
    parent_id: UUID = Depends(get_current_user_id),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    try:
        return await auth_service.set_processing_restricted(parent_id, True)
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        ) from e
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.post("/processing/unrestrict", response_model=UserResponse)
@limiter.limit(settings.auth_rate_limit)
async def unrestrict_processing(
    request: Request,
    parent_id: UUID = Depends(get_current_user_id),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    try:
        return await auth_service.set_processing_restricted(parent_id, False)
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        ) from e
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit(settings.auth_rate_limit)
async def delete_me(
    request: Request,
    parent_id: UUID = Depends(get_current_user_id),
    auth_service: AuthService = Depends(get_auth_service),
) -> None:
    try:
        await auth_service.delete_account(parent_id)
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        ) from e
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        ) from e
