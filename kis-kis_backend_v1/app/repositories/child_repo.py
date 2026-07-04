from typing import Optional, List
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.child import Child
from app.repositories.base_repo import BaseRepository


class ChildRepository(BaseRepository[Child]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, Child)

    async def get_by_parent_id(self, parent_id: UUID) -> List[Child]:
        query = select(Child).where(Child.parent_id == parent_id).order_by(Child.id)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def get_by_parent_and_name(
        self, parent_id: UUID, name: str
    ) -> Optional[Child]:
        query = select(Child).where(Child.parent_id == parent_id, Child.name == name)
        result = await self.db.execute(query)
        return result.scalars().first()
