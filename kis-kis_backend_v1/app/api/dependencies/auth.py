from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.chat_access import ChatAccess
from app.database import get_db
from app.repositories.child_repo import ChildRepository
from app.services.child_token import (
    ChildTokenError,
    get_child_token_service,
    is_child_token,
)
from app.services.parent_token import (
    ParentTokenError,
    get_parent_token_service,
    is_parent_token,
)

security = HTTPBearer(auto_error=False)


def _bearer_token(
    credentials: HTTPAuthorizationCredentials | None,
) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials


async def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> UUID:
    token = _bearer_token(credentials)
    try:
        return get_parent_token_service().decode_token(token).user_id
    except ParentTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


async def get_current_user(
    parent_id: UUID = Depends(get_current_user_id),
) -> dict:
    return {"id": str(parent_id), "uid": str(parent_id)}


async def get_current_user_uid(
    parent_id: UUID = Depends(get_current_user_id),
) -> UUID:
    return parent_id


async def get_chat_access(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> ChatAccess:
    token = _bearer_token(credentials)

    if is_child_token(token):
        try:
            claims = get_child_token_service().decode_token(token)
            child = await ChildRepository(db).get_by_id(claims.child_id)
            if not child or child.token_version != claims.token_version:
                raise ChildTokenError("Child session is no longer valid")
            access = ChatAccess(
                scoped_child_id=claims.child_id,
                child_token_version=claims.token_version,
            )
        except ChildTokenError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e),
                headers={"WWW-Authenticate": "Bearer"},
            ) from e
    elif is_parent_token(token):
        try:
            claims = get_parent_token_service().decode_token(token)
        except ParentTokenError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e),
                headers={"WWW-Authenticate": "Bearer"},
            ) from e
        access = ChatAccess(parent_id=claims.user_id)
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    request.state.chat_access = access
    return access


def ensure_child_id_matches_access(child_id: UUID, access: ChatAccess) -> None:
    if access.is_child_session and access.scoped_child_id != child_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token is not valid for this child profile",
        )
