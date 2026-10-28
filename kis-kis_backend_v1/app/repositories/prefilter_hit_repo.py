from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.privacy import journal_retention_cutoff
from app.models.prefilter_hit import PrefilterHit
from app.repositories.base_repo import BaseRepository


class PrefilterHitRepository(BaseRepository[PrefilterHit]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db, PrefilterHit)

    async def delete_expired(self, cutoff: datetime | None = None) -> int:
        result = await self.db.execute(
            delete(PrefilterHit).where(
                PrefilterHit.created_at < (cutoff or journal_retention_cutoff())
            )
        )
        return int(result.rowcount or 0)

    async def delete_by_child(self, child_id: UUID) -> int:
        result = await self.db.execute(
            delete(PrefilterHit).where(PrefilterHit.child_id == child_id)
        )
        return int(result.rowcount or 0)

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

