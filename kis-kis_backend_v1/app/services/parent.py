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
from app.core.exceptions import (
    UserNotFoundError,
    ChildNotFoundError,
    DuplicateChildError,
    DatabaseError,
)
from app.core.transactions import TransactionMixin
from app.services.child_token import get_child_token_service

logger = structlog.get_logger()


class ParentService(TransactionMixin):
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.child_repo = ChildRepository(db)
        self.prefilter_hit_repo = PrefilterHitRepository(db)

    async def _get_parent_by_firebase_uid(self, firebase_uid: str):
        user = await self.user_repo.get_by_firebase_uid(firebase_uid)
        if not user:
            raise UserNotFoundError(f"User with firebase_uid {firebase_uid} not found")
        return user

    async def _get_child_with_owner_check(self, child_id: UUID, parent_id: UUID):
        child = await self.child_repo.get_by_id(child_id)
        if not child:
            raise ChildNotFoundError(f"Child with id {child_id} not found")
        if child.parent_id != parent_id:
            raise ChildNotFoundError("Child not found for this parent")
        return child

    async def issue_child_token(
        self, firebase_uid: str, child_id: UUID
    ) -> ChildTokenResponse:
        logger.info(
            "Issuing child session token",
            firebase_uid=firebase_uid,
            child_id=str(child_id),
        )

        try:
            parent = await self._get_parent_by_firebase_uid(firebase_uid)
            child = await self._get_child_with_owner_check(child_id, parent.id)

            token, expires_in = get_child_token_service().create_token(
                child_id, parent.id, child.token_version
            )

            return ChildTokenResponse(
                access_token=token,
                child_id=child_id,
                expires_in=expires_in,
            )
        except (UserNotFoundError, ChildNotFoundError):
            raise
        except Exception as e:
            logger.error(
                "Failed to issue child token",
                error=str(e),
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to issue child token: {e}") from e

    async def revoke_child_tokens(self, firebase_uid: str, child_id: UUID) -> None:
        logger.info(
            "Revoking child session tokens",
            firebase_uid=firebase_uid,
            child_id=str(child_id),
        )

        try:
            parent = await self._get_parent_by_firebase_uid(firebase_uid)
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
        firebase_uid: str,
        child_data: ChildCreate,
    ) -> ChildResponse:
        logger.info("Creating child", firebase_uid=firebase_uid, name=child_data.name)

        try:
            parent = await self._get_parent_by_firebase_uid(firebase_uid)

            existing = await self.child_repo.get_by_parent_and_name(
                parent.id, child_data.name
            )
            if existing:
                raise DuplicateChildError(
                    f"Child with name '{child_data.name}' already exists"
                )

            child = await self.child_repo.create(
                {
                    "parent_id": parent.id,
                    "name": child_data.name,
                    "grade": child_data.grade,
                    "avatar_type": child_data.avatar_type,
                    "teaching_profile": child_data.teaching_profile,
                    "safety_level": child_data.safety_level,
                    "custom_instructions": child_data.custom_instructions,
                }
            )
            child = await self._commit_and_refresh(child)

            logger.info(
                "Child created successfully",
                child_id=str(child.id),
                parent_id=str(parent.id),
            )

            return ChildResponse.model_validate(child)

        except (UserNotFoundError, DuplicateChildError):
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to create child",
                error=str(e),
                firebase_uid=firebase_uid,
                exc_info=True,
            )
            raise DatabaseError(f"Failed to create child: {e}") from e

    async def get_children(self, firebase_uid: str) -> List[ChildResponse]:
        logger.info("Fetching children", firebase_uid=firebase_uid)

        try:
            parent = await self._get_parent_by_firebase_uid(firebase_uid)
            children = await self.child_repo.get_by_parent_id(parent.id)

            logger.info("Children fetched", count=len(children))
            return [ChildResponse.model_validate(child) for child in children]

        except UserNotFoundError:
            raise
        except Exception as e:
            logger.error(
                "Failed to fetch children",
                error=str(e),
                firebase_uid=firebase_uid,
                exc_info=True,
            )
            raise DatabaseError(f"Failed to fetch children: {e}") from e

    async def get_child(self, firebase_uid: str, child_id: UUID) -> ChildResponse:
        logger.info("Fetching child", firebase_uid=firebase_uid, child_id=str(child_id))

        try:
            parent = await self._get_parent_by_firebase_uid(firebase_uid)
            child = await self._get_child_with_owner_check(child_id, parent.id)

            return ChildResponse.model_validate(child)

        except (UserNotFoundError, ChildNotFoundError):
            raise
        except Exception as e:
            logger.error(
                "Failed to fetch child",
                error=str(e),
                firebase_uid=firebase_uid,
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to fetch child: {e}") from e

    async def update_child(
        self,
        firebase_uid: str,
        child_id: UUID,
        update_data: ChildUpdate,
    ) -> ChildResponse:
        logger.info("Updating child", firebase_uid=firebase_uid, child_id=str(child_id))

        try:
            parent = await self._get_parent_by_firebase_uid(firebase_uid)
            await self._get_child_with_owner_check(child_id, parent.id)

            update_dict = update_data.model_dump(exclude_unset=True)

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
                firebase_uid=firebase_uid,
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to update child: {e}") from e

    async def delete_child(
        self,
        firebase_uid: str,
        child_id: UUID,
    ) -> bool:
        logger.info("Deleting child", firebase_uid=firebase_uid, child_id=str(child_id))

        try:
            parent = await self._get_parent_by_firebase_uid(firebase_uid)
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
                firebase_uid=firebase_uid,
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to delete child: {e}") from e

    async def list_safety_events(
        self,
        firebase_uid: str,
        child_id: UUID,
        limit: int,
        offset: int,
    ) -> SafetyEventListResponse:
        try:
            parent = await self._get_parent_by_firebase_uid(firebase_uid)
            await self._get_child_with_owner_check(child_id, parent.id)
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
