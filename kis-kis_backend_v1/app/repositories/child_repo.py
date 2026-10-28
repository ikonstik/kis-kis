from typing import Optional, List
from uuid import UUID
from sqlalchemy import select, update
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

    async def increment_token_versions_for_parent(self, parent_id: UUID) -> None:
        await self.db.execute(
            update(Child)
            .where(Child.parent_id == parent_id)
            .values(token_version=Child.token_version + 1)
            .execution_options(synchronize_session=False)
        )

    async def increment_stars(self, child_id: UUID, delta: int) -> int:
        statement = (
            update(Child)
            .where(Child.id == child_id)
            .values(stars_earned=Child.stars_earned + delta)
            .returning(Child.stars_earned)
            .execution_options(synchronize_session=False)
        )
        result = await self.db.execute(statement)
        return result.scalar_one()
