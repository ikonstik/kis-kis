from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.consent_catalog import CONSENTS
from app.core.datetime_utils import utc_now
from app.models.consent_record import ConsentRecord
from app.repositories.base_repo import BaseRepository


class ConsentRecordRepository(BaseRepository):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(db, ConsentRecord)

    async def get_current(
        self,
        user_id: UUID,
        consent_type: str,
        child_id: Optional[UUID] = None,
    ) -> Optional[ConsentRecord]:
        query = select(ConsentRecord).where(
            ConsentRecord.user_id == user_id,
            ConsentRecord.consent_type == consent_type,
        )
        if child_id is None:
            query = query.where(ConsentRecord.child_id.is_(None))
        else:
            query = query.where(ConsentRecord.child_id == child_id)
        result = await self.db.execute(query)
        return result.scalars().first()

    async def list_by_user(
        self, user_id: UUID, *, account_only: bool = False
    ) -> list[ConsentRecord]:
        query = select(ConsentRecord).where(ConsentRecord.user_id == user_id)
        if account_only:
            query = query.where(ConsentRecord.child_id.is_(None))
        query = query.order_by(ConsentRecord.consent_type, ConsentRecord.created_at)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def upsert(
        self,
        user_id: UUID,
        consent_type: str,
        granted: bool,
        child_id: Optional[UUID] = None,
    ) -> ConsentRecord:
        spec = CONSENTS[consent_type]
        now = utc_now()
        existing = await self.get_current(user_id, consent_type, child_id)
        if existing:
            was_granted = existing.granted is True
            existing.granted = granted
            existing.decided_at = now
            existing.text_version = spec.version
            existing.text_title = spec.title
            existing.text_body = spec.body
            if granted:
                if existing.granted_at is None:
                    existing.granted_at = now
                existing.withdrawn_at = None
            elif was_granted:
                existing.withdrawn_at = now
            await self.db.flush()
            await self.db.refresh(existing)
            return existing

        return await self.create(
            {
                "user_id": user_id,
                "child_id": child_id,
                "consent_type": consent_type,
                "granted": granted,
                "decided_at": now,
                "granted_at": now if granted else None,
                "withdrawn_at": None,
                "text_version": spec.version,
                "text_title": spec.title,
                "text_body": spec.body,
            }
        )
