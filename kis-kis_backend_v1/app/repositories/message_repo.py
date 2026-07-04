from typing import List, Optional
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.message import Message
from app.repositories.base_repo import BaseRepository


class MessageRepository(BaseRepository[Message]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, Message)

    async def get_by_chat_session_id(self, chat_session_id: UUID) -> List[Message]:
        query = (
            select(Message)
            .where(Message.chat_session_id == chat_session_id)
            .order_by(Message.created_at, Message.id)
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def count_by_chat_session_id(self, chat_session_id: UUID) -> int:
        query = (
            select(func.count())
            .select_from(Message)
            .where(Message.chat_session_id == chat_session_id)
        )
        result = await self.db.execute(query)
        return result.scalar_one()

    def _older_than_filter(self, query, reference: Message):
        return query.where(
            or_(
                Message.created_at < reference.created_at,
                (Message.created_at == reference.created_at)
                & (Message.id < reference.id),
            )
        )

    async def get_page(
        self,
        chat_session_id: UUID,
        limit: int = 50,
        before_id: Optional[UUID] = None,
    ) -> List[Message]:
        """Latest page of messages in chronological order (oldest → newest)."""
        query = select(Message).where(Message.chat_session_id == chat_session_id)

        if before_id is not None:
            reference = await self.get_by_id(before_id)
            if reference is None:
                return []
            query = self._older_than_filter(query, reference)

        query = query.order_by(
            Message.created_at.desc(), Message.id.desc()
        ).limit(limit)
        result = await self.db.execute(query)
        messages = list(result.scalars().all())
        messages.reverse()
        return messages

    async def has_messages_before(
        self, chat_session_id: UUID, message_id: UUID
    ) -> bool:
        reference = await self.get_by_id(message_id)
        if reference is None:
            return False

        query = (
            select(Message.id)
            .where(Message.chat_session_id == chat_session_id)
            .limit(1)
        )
        query = self._older_than_filter(query, reference)
        result = await self.db.execute(query)
        return result.scalar_one_or_none() is not None
