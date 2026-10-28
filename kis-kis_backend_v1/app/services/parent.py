import structlog
from typing import List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.user_repo import UserRepository
from app.repositories.child_repo import ChildRepository
from app.repositories.prefilter_hit_repo import PrefilterHitRepository
from app.schemas.child import ChildCreate, ChildUpdate, ChildResponse
from app.schemas.child_token import ChildTokenResponse
from app.schemas.safety import SafetyEventListResponse, SafetyEventResponse
from app.core.datetime_utils import utc_now
from app.core.exceptions import (
    UserNotFoundError,
    ChildNotFoundError,
    DuplicateChildError,
    DatabaseError,
    ConsentRequiredError,
    ProcessingRestrictedError,
)
from app.core.consent_catalog import JOURNAL, LEGAL_REP
from app.core.privacy import ensure_processing_allowed, ensure_stored_legal_rep_consent
from app.repositories.consent_record_repo import ConsentRecordRepository
from app.core.transactions import TransactionMixin
from app.services.child_token import get_child_token_service

logger = structlog.get_logger()


class ParentService(TransactionMixin):
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.child_repo = ChildRepository(db)
        self.prefilter_hit_repo = PrefilterHitRepository(db)
        self.consent_repo = ConsentRecordRepository(db)

    async def _get_parent(self, parent_id: UUID):
        user = await self.user_repo.get_by_id(parent_id)
        if not user:
            raise UserNotFoundError(f"User with id {parent_id} not found")
        return user

    async def _get_child_with_owner_check(self, child_id: UUID, parent_id: UUID):
        child = await self.child_repo.get_by_id(child_id)
        if not child:
            raise ChildNotFoundError(f"Child with id {child_id} not found")
        if child.parent_id != parent_id:
            raise ChildNotFoundError("Child not found for this parent")
        return child

    async def issue_child_token(
        self, parent_id: UUID, child_id: UUID
    ) -> ChildTokenResponse:
        logger.info(
            "Issuing child session token",
            parent_id=str(parent_id),
            child_id=str(child_id),
        )

        try:
            parent = await self._get_parent(parent_id)
            ensure_processing_allowed(parent)
            child = await self._get_child_with_owner_check(child_id, parent.id)

            token, expires_in = get_child_token_service().create_token(
                child_id, parent.id, child.token_version
            )

            return ChildTokenResponse(
                access_token=token,
                child_id=child_id,
                expires_in=expires_in,
            )
        except (UserNotFoundError, ChildNotFoundError, ProcessingRestrictedError):
            raise
        except Exception as e:
            logger.error(
                "Failed to issue child token",
                error=str(e),
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to issue child token: {e}") from e

    async def revoke_child_tokens(self, parent_id: UUID, child_id: UUID) -> None:
        logger.info(
            "Revoking child session tokens",
            parent_id=str(parent_id),
            child_id=str(child_id),
        )

        try:
            parent = await self._get_parent(parent_id)
            child = await self._get_child_with_owner_check(child_id, parent.id)
            await self.child_repo.update(
                child_id, {"token_version": child.token_version + 1}
            )
            await self._commit()
            logger.info("Child session tokens revoked", child_id=str(child_id))
        except (UserNotFoundError, ChildNotFoundError):
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to revoke child tokens",
                error=str(e),
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to revoke child tokens: {e}") from e

    async def create_child(
        self,
        parent_id: UUID,
        child_data: ChildCreate,
    ) -> ChildResponse:
        logger.info("Creating child", parent_id=str(parent_id), name=child_data.name)

        try:
            parent = await self._get_parent(parent_id)
            ensure_processing_allowed(parent)
            ensure_stored_legal_rep_consent(parent)

            existing = await self.child_repo.get_by_parent_and_name(
                parent.id, child_data.name
            )
            if existing:
                raise DuplicateChildError(
                    f"Child with name '{child_data.name}' already exists"
                )

            now = utc_now()
            journal_consent = bool(getattr(parent, "journal_consent", False))
            child = await self.child_repo.create(
                {
                    "parent_id": parent.id,
                    "name": child_data.name,
                    "grade": child_data.grade,
                    "avatar_type": child_data.avatar_type,
                    "teaching_profile": child_data.teaching_profile,
                    "safety_level": child_data.safety_level,
                    "custom_instructions": child_data.custom_instructions,
                    "legal_rep_consent": True,
                    "legal_rep_consent_at": now,
                    "journal_consent": journal_consent,
                    "journal_consent_at": now if journal_consent else None,
                }
            )
            await self.consent_repo.upsert(
                parent.id, LEGAL_REP, True, child_id=child.id
            )
            await self.consent_repo.upsert(
                parent.id, JOURNAL, journal_consent, child_id=child.id
            )
            child = await self._commit_and_refresh(child)

            logger.info(
                "Child created successfully",
                child_id=str(child.id),
                parent_id=str(parent.id),
            )

            return ChildResponse.model_validate(child)

        except (
            UserNotFoundError,
            DuplicateChildError,
            ProcessingRestrictedError,
            ConsentRequiredError,
        ):
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to create child",
                error=str(e),
                parent_id=str(parent_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to create child: {e}") from e

    async def get_children(self, parent_id: UUID) -> List[ChildResponse]:
        logger.info("Fetching children", parent_id=str(parent_id))

        try:
            parent = await self._get_parent(parent_id)
            children = await self.child_repo.get_by_parent_id(parent.id)

            logger.info("Children fetched", count=len(children))
            return [ChildResponse.model_validate(child) for child in children]

        except UserNotFoundError:
            raise
        except Exception as e:
            logger.error(
                "Failed to fetch children",
                error=str(e),
                parent_id=str(parent_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to fetch children: {e}") from e

    async def get_child(self, parent_id: UUID, child_id: UUID) -> ChildResponse:
        logger.info("Fetching child", parent_id=str(parent_id), child_id=str(child_id))

        try:
            parent = await self._get_parent(parent_id)
            child = await self._get_child_with_owner_check(child_id, parent.id)

            return ChildResponse.model_validate(child)

        except (UserNotFoundError, ChildNotFoundError):
            raise
        except Exception as e:
            logger.error(
                "Failed to fetch child",
                error=str(e),
                parent_id=str(parent_id),
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to fetch child: {e}") from e

    async def update_child(
        self,
        parent_id: UUID,
        child_id: UUID,
        update_data: ChildUpdate,
    ) -> ChildResponse:
        logger.info("Updating child", parent_id=str(parent_id), child_id=str(child_id))

        try:
            parent = await self._get_parent(parent_id)
            await self._get_child_with_owner_check(child_id, parent.id)
            update_dict = update_data.model_dump(exclude_unset=True)

            if "journal_consent" in update_dict:
                granted = bool(update_dict["journal_consent"])
                update_dict["journal_consent"] = granted
                update_dict["journal_consent_at"] = utc_now() if granted else None
                await self.consent_repo.upsert(
                    parent.id, JOURNAL, granted, child_id=child_id
                )
                if not granted:
                    await self.prefilter_hit_repo.delete_by_child(child_id)

            if not update_dict:
                child = await self.child_repo.get_by_id(child_id)
            else:
                child = await self.child_repo.update(child_id, update_dict)
                child = await self._commit_and_refresh(child)

            logger.info("Child updated successfully", child_id=str(child_id))
            return ChildResponse.model_validate(child)

        except (UserNotFoundError, ChildNotFoundError):
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to update child",
                error=str(e),
                parent_id=str(parent_id),
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to update child: {e}") from e

    async def delete_child(
        self,
        parent_id: UUID,
        child_id: UUID,
    ) -> bool:
        logger.info("Deleting child", parent_id=str(parent_id), child_id=str(child_id))

        try:
            parent = await self._get_parent(parent_id)
            await self._get_child_with_owner_check(child_id, parent.id)

            result = await self.child_repo.delete(child_id)
            await self._commit()

            if result:
                logger.info("Child deleted successfully", child_id=str(child_id))

            return result

        except (UserNotFoundError, ChildNotFoundError):
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to delete child",
                error=str(e),
                parent_id=str(parent_id),
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to delete child: {e}") from e

    async def list_safety_events(
        self,
        parent_id: UUID,
        child_id: UUID,
        limit: int,
        offset: int,
    ) -> SafetyEventListResponse:
        try:
            parent = await self._get_parent(parent_id)
            child = await self._get_child_with_owner_check(child_id, parent.id)
            await self.prefilter_hit_repo.delete_expired()
            if child.journal_consent is not True:
                await self._commit()
                return SafetyEventListResponse(
                    events=[],
                    total=0,
                    limit=limit,
                    offset=offset,
                    has_more=False,
                )
            events, total = await self.prefilter_hit_repo.list_by_child_paginated(
                child_id,
                parent.id,
                limit,
                offset,
            )
            await self._commit()
            return SafetyEventListResponse(
                events=[SafetyEventResponse.model_validate(item) for item in events],
                total=total,
                limit=limit,
                offset=offset,
                has_more=offset + len(events) < total,
            )
        except (UserNotFoundError, ChildNotFoundError):
            await self._rollback()
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to list safety events",
                error=str(e),
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to list safety events: {e}") from e
