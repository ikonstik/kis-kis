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
from app.services.firebase import verify_firebase_token

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    try:
        return await verify_firebase_token(token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        ) from e
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to verify token",
        ) from e


async def get_current_user_uid(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> str:
    user_data = await get_current_user(credentials)
    uid = user_data.get("uid")
    if not uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token: missing uid",
        )
    return uid


async def get_chat_access(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> ChatAccess:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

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
    else:
        try:
            user_data = await verify_firebase_token(token)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e),
                headers={"WWW-Authenticate": "Bearer"},
            ) from e
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to verify token",
            ) from e

        uid = user_data.get("uid")
        if not uid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing uid",
            )
        access = ChatAccess(firebase_uid=uid)

    request.state.chat_access = access
    return access


def ensure_child_id_matches_access(child_id: UUID, access: ChatAccess) -> None:
    if access.is_child_session and access.scoped_child_id != child_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token is not valid for this child profile",
        )
