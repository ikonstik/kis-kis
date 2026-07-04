from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.models.user import User
from app.repositories.base_repo import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: AsyncSession):
        super().__init__(db, User)

    async def get_by_firebase_uid(self, firebase_uid: str) -> Optional[User]:
        query = select(User).where(User.firebase_uid == firebase_uid).order_by(User.id)
        result = await self.db.execute(query)
        return result.scalars().first()

    async def get_by_email(self, email: str) -> Optional[User]:
        query = select(User).where(User.email == email).order_by(User.id)
        result = await self.db.execute(query)
        return result.scalars().first()
