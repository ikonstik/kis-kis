from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.auth import AuthService
from app.services.parent import ParentService
from app.services.chat import ChatService
from app.services.assignment import AssignmentService


async def get_auth_service(
    db: AsyncSession = Depends(get_db),
) -> AuthService:
    return AuthService(db)


async def get_parent_service(
    db: AsyncSession = Depends(get_db),
) -> ParentService:
    return ParentService(db)


async def get_chat_service(
    db: AsyncSession = Depends(get_db),
) -> ChatService:
    return ChatService(db)


async def get_assignment_service(
    db: AsyncSession = Depends(get_db),
) -> AssignmentService:
    return AssignmentService(db)
