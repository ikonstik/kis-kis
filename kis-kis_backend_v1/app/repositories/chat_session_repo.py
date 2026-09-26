from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat_session import ChatSession
from app.repositories.base_repo import BaseRepository


class ChatSessionRepository(BaseRepository[ChatSession]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, ChatSession)

    async def get_by_child_id(self, child_id: UUID) -> List[ChatSession]:
        sessions, _ = await self.get_by_child_id_paginated(child_id)
        return sessions

    async def get_by_child_id_paginated(
        self,
        child_id: UUID,
        limit: int = 20,
        offset: int = 0,
        kind: Optional[str] = None,
    ) -> Tuple[List[ChatSession], int]:
        filters = [ChatSession.child_id == child_id]
        if kind:
            filters.append(ChatSession.kind == kind)
        base = select(ChatSession).where(*filters)
        count_query = (
            select(func.count())
            .select_from(ChatSession)
            .where(*filters)
        )
        total = (await self.db.execute(count_query)).scalar_one()

        query = (
            base.order_by(ChatSession.updated_at.desc(), ChatSession.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def get_active_by_child_id(
        self, child_id: UUID, kind: str = "chat"
    ) -> Optional[ChatSession]:
        query = select(ChatSession).where(
            ChatSession.child_id == child_id,
            ChatSession.is_active == True,  # noqa: E712
            ChatSession.kind == kind,
        ).limit(1)
        result = await self.db.execute(query)
        return result.scalars().first()
