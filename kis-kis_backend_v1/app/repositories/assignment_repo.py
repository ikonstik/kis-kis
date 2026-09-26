from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.assignment import Assignment, AssignmentTask
from app.repositories.base_repo import BaseRepository


class AssignmentRepository(BaseRepository[Assignment]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, Assignment)

    async def get_with_tasks(self, assignment_id: UUID) -> Optional[Assignment]:
        query = (
            select(Assignment)
            .options(selectinload(Assignment.tasks))
            .where(Assignment.id == assignment_id)
        )
        result = await self.db.execute(query)
        return result.scalars().first()

    async def get_by_chat_session_id(self, chat_session_id: UUID) -> Optional[Assignment]:
        query = (
            select(Assignment)
            .options(selectinload(Assignment.tasks))
            .where(Assignment.chat_session_id == chat_session_id)
        )
        result = await self.db.execute(query)
        return result.scalars().first()

    async def get_by_chat_session_id_for_update(
        self, chat_session_id: UUID
    ) -> Optional[Assignment]:
        query = (
            select(Assignment)
            .options(selectinload(Assignment.tasks))
            .where(Assignment.chat_session_id == chat_session_id)
            .with_for_update()
        )
        result = await self.db.execute(query)
        return result.scalars().first()

    async def list_by_child_id(self, child_id: UUID) -> List[Assignment]:
        query = (
            select(Assignment)
            .options(selectinload(Assignment.tasks))
            .where(Assignment.child_id == child_id)
            .order_by(Assignment.created_at.desc())
        )
        result = await self.db.execute(query)
        return list(result.scalars().all())


class AssignmentTaskRepository(BaseRepository[AssignmentTask]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, AssignmentTask)
