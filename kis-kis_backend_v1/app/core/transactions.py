from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession


class TransactionMixin:

    db: AsyncSession

    async def _commit(self) -> None:
        await self.db.commit()

    async def _rollback(self) -> None:
        await self.db.rollback()

    async def _commit_and_refresh(self, entity: Any) -> Any:
        await self.db.commit()
        await self.db.refresh(entity)
        return entity
