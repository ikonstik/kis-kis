from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.prefilter_hit import PrefilterHit
from app.repositories.base_repo import BaseRepository


class PrefilterHitRepository(BaseRepository[PrefilterHit]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db, PrefilterHit)

    async def list_by_child_paginated(
        self,
        child_id: UUID,
        parent_id: UUID,
        limit: int,
        offset: int,
    ) -> tuple[list[PrefilterHit], int]:
        filters = (
            PrefilterHit.child_id == child_id,
            PrefilterHit.parent_id == parent_id,
        )
        total_result = await self.db.execute(
            select(func.count(PrefilterHit.id)).where(*filters)
        )
        total = int(total_result.scalar_one())
        result = await self.db.execute(
            select(PrefilterHit)
            .where(*filters)
            .order_by(PrefilterHit.created_at.desc(), PrefilterHit.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all()), total

