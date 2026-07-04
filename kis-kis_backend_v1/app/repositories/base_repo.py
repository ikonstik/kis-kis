from typing import Any, Generic, Optional, TypeVar
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Persistence helpers: flush only; commit/rollback in services."""

    def __init__(self, db: AsyncSession, model: type) -> None:
        self.db = db
        self.model = model

    async def get_by_id(self, obj_id: UUID) -> Any:
        query = select(self.model).where(self.model.id == obj_id)
        result = await self.db.execute(query)
        return result.scalars().first()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[Any]:
        query = select(self.model).order_by(self.model.id).limit(limit).offset(offset)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def create(self, data: dict) -> Any:
        obj = self.model(**data)
        self.db.add(obj)
        await self.db.flush()
        await self.db.refresh(obj)
        return obj

    async def update(self, obj_id: UUID, data: dict) -> Optional[Any]:
        obj = await self.get_by_id(obj_id)
        if not obj:
            return None
        for key, value in data.items():
            if hasattr(obj, key):
                setattr(obj, key, value)
        await self.db.flush()
        await self.db.refresh(obj)
        return obj

    async def delete(self, obj_id: UUID) -> bool:
        obj = await self.get_by_id(obj_id)
        if not obj:
            return False
        await self.db.delete(obj)
        await self.db.flush()
        return True
