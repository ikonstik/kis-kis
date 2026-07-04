import structlog
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.user_repo import UserRepository
from app.schemas.user import UserUpdate, UserResponse, FirebaseUserData
from app.core.exceptions import UserNotFoundError, DatabaseError
from app.core.transactions import TransactionMixin

logger = structlog.get_logger()


class AuthService(TransactionMixin):
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)

    async def authenticate_or_create(
        self, firebase_data: FirebaseUserData
    ) -> UserResponse:
        logger.info(
            "Authenticating user",
            firebase_uid=firebase_data.uid,
            email=firebase_data.email,
        )

        try:
            user = await self.user_repo.get_by_firebase_uid(firebase_data.uid)

            if not user:
                logger.info(
                    "User not found, creating new user", email=firebase_data.email
                )

                user = await self.user_repo.create(
                    {
                        "firebase_uid": firebase_data.uid,
                        "email": firebase_data.email or "",
                    }
                )
                user = await self._commit_and_refresh(user)

                logger.info("User created successfully", user_id=str(user.id))
            else:
                logger.info("User authenticated successfully", user_id=str(user.id))

            return UserResponse.model_validate(user)

        except Exception as e:
            await self._rollback()
            logger.error(
                "Authentication failed",
                error=str(e),
                firebase_uid=firebase_data.uid,
                exc_info=True,
            )
            raise DatabaseError(f"Failed to authenticate user: {e}") from e

    async def get_user_by_firebase_uid(self, firebase_uid: str) -> UserResponse:
        logger.debug("Fetching user by Firebase UID", firebase_uid=firebase_uid)

        try:
            user = await self.user_repo.get_by_firebase_uid(firebase_uid)

            if not user:
                raise UserNotFoundError(
                    f"User with firebase_uid {firebase_uid} not found"
                )

            return UserResponse.model_validate(user)

        except UserNotFoundError:
            raise
        except Exception as e:
            logger.error(
                "Failed to fetch user by Firebase UID",
                error=str(e),
                firebase_uid=firebase_uid,
                exc_info=True,
            )
            raise DatabaseError(f"Failed to fetch user: {e}") from e

    async def get_user_by_id(self, user_id: str) -> UserResponse:
        logger.debug("Fetching user by ID", user_id=user_id)

        try:
            user = await self.user_repo.get_by_id(user_id)

            if not user:
                raise UserNotFoundError(f"User with id {user_id} not found")

            return UserResponse.model_validate(user)

        except UserNotFoundError:
            raise
        except Exception as e:
            logger.error(
                "Failed to fetch user by ID",
                error=str(e),
                user_id=user_id,
                exc_info=True,
            )
            raise DatabaseError(f"Failed to fetch user: {e}") from e

    async def update_user(
        self, firebase_uid: str, update_data: UserUpdate
    ) -> UserResponse:
        logger.info("Updating user", firebase_uid=firebase_uid)

        try:
            user = await self.user_repo.get_by_firebase_uid(firebase_uid)
            if not user:
                raise UserNotFoundError(
                    f"User with firebase_uid {firebase_uid} not found"
                )

            update_dict = update_data.model_dump(exclude_unset=True, exclude_none=True)
            if update_dict:
                user = await self.user_repo.update(user.id, update_dict)
                user = await self._commit_and_refresh(user)
                logger.info("User updated successfully", user_id=str(user.id))

            return UserResponse.model_validate(user)

        except UserNotFoundError:
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to update user",
                error=str(e),
                firebase_uid=firebase_uid,
                exc_info=True,
            )
            raise DatabaseError(f"Failed to update user: {e}") from e
