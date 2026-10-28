from uuid import UUID

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.datetime_utils import utc_now
from app.core.exceptions import (
    ConsentRequiredError,
    DatabaseError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    UserNotFoundError,
)
from app.core.consent_catalog import JOURNAL, LEGAL_REP, PARENT_PD
from app.core.password import hash_password, verify_password
from app.core.privacy import ensure_legal_rep_consent, ensure_parent_consent
from app.core.transactions import TransactionMixin
from app.repositories.child_repo import ChildRepository
from app.repositories.consent_record_repo import ConsentRecordRepository
from app.repositories.user_repo import UserRepository
from app.schemas.user import ConsentFactResponse, UserResponse, UserUpdate
from app.services.parent_token import get_parent_token_service

logger = structlog.get_logger()


class AuthService(TransactionMixin):
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.child_repo = ChildRepository(db)
        self.consent_repo = ConsentRecordRepository(db)

    async def _to_user_response(self, user) -> UserResponse:
        records = await self.consent_repo.list_by_user(user.id, account_only=True)
        payload = UserResponse.model_validate(user)
        return payload.model_copy(
            update={
                "consents": [
                    ConsentFactResponse.model_validate(record) for record in records
                ]
            }
        )

    async def _issue_session(self, user) -> tuple[UserResponse, str, int]:
        token, expires_in = get_parent_token_service().create_token(user.id)
        return await self._to_user_response(user), token, expires_in

    async def register(
        self,
        email: str,
        password: str,
        parent_consent: bool,
        legal_rep_consent: bool,
        journal_consent: bool = False,
    ) -> tuple[UserResponse, str, int]:
        ensure_parent_consent(parent_consent)
        ensure_legal_rep_consent(legal_rep_consent)
        normalized_email = email.strip().lower()
        logger.info("Registering parent", email=normalized_email)

        try:
            existing = await self.user_repo.get_by_email(normalized_email)
            if existing:
                raise EmailAlreadyExistsError("Этот email уже зарегистрирован")

            now = utc_now()
            user = await self.user_repo.create(
                {
                    "email": normalized_email,
                    "password_hash": hash_password(password),
                    "parent_consent": True,
                    "parent_consent_at": now,
                    "legal_rep_consent": True,
                    "legal_rep_consent_at": now,
                    "journal_consent": journal_consent,
                    "journal_consent_at": now if journal_consent else None,
                    "processing_restricted": False,
                }
            )
            await self.consent_repo.upsert(user.id, PARENT_PD, True)
            await self.consent_repo.upsert(user.id, LEGAL_REP, True)
            await self.consent_repo.upsert(user.id, JOURNAL, journal_consent)
            user = await self._commit_and_refresh(user)
            logger.info("Parent registered", user_id=str(user.id))
            return await self._issue_session(user)
        except (EmailAlreadyExistsError, ConsentRequiredError):
            raise
        except Exception as e:
            await self._rollback()
            logger.error("Registration failed", error=str(e), exc_info=True)
            raise DatabaseError(f"Failed to register user: {e}") from e

    async def login(self, email: str, password: str) -> tuple[UserResponse, str, int]:
        normalized_email = email.strip().lower()
        logger.info("Parent login", email=normalized_email)

        try:
            user = await self.user_repo.get_by_email(normalized_email)
            if not user or not verify_password(password, user.password_hash):
                raise InvalidCredentialsError("Неверный email или пароль")
            logger.info("Parent authenticated", user_id=str(user.id))
            return await self._issue_session(user)
        except InvalidCredentialsError:
            raise
        except Exception as e:
            logger.error("Login failed", error=str(e), exc_info=True)
            raise DatabaseError(f"Failed to login: {e}") from e

    async def get_user_by_id(self, user_id: UUID) -> UserResponse:
        logger.debug("Fetching user by ID", user_id=str(user_id))

        try:
            user = await self.user_repo.get_by_id(user_id)

            if not user:
                raise UserNotFoundError(f"User with id {user_id} not found")

            return await self._to_user_response(user)

        except UserNotFoundError:
            raise
        except Exception as e:
            logger.error(
                "Failed to fetch user by ID",
                error=str(e),
                user_id=str(user_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to fetch user: {e}") from e

    async def update_user(
        self, user_id: UUID, update_data: UserUpdate
    ) -> UserResponse:
        logger.info("Updating user", user_id=str(user_id))

        try:
            user = await self.user_repo.get_by_id(user_id)
            if not user:
                raise UserNotFoundError(f"User with id {user_id} not found")

            update_dict: dict = {}
            if update_data.email is not None:
                normalized_email = update_data.email.strip().lower()
                existing = await self.user_repo.get_by_email(normalized_email)
                if existing and existing.id != user.id:
                    raise EmailAlreadyExistsError("Этот email уже зарегистрирован")
                update_dict["email"] = normalized_email

            if update_data.password is not None:
                if not update_data.current_password or not verify_password(
                    update_data.current_password, user.password_hash
                ):
                    raise InvalidCredentialsError("Неверный текущий пароль")
                update_dict["password_hash"] = hash_password(update_data.password)

            if update_dict:
                user = await self.user_repo.update(user.id, update_dict)
                user = await self._commit_and_refresh(user)
                logger.info("User updated successfully", user_id=str(user.id))

            return await self._to_user_response(user)

        except (UserNotFoundError, EmailAlreadyExistsError, InvalidCredentialsError):
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to update user",
                error=str(e),
                user_id=str(user_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to update user: {e}") from e

    async def set_processing_restricted(
        self, user_id: UUID, restricted: bool
    ) -> UserResponse:
        try:
            user = await self.user_repo.get_by_id(user_id)
            if not user:
                raise UserNotFoundError(f"User with id {user_id} not found")

            user = await self.user_repo.update(
                user.id, {"processing_restricted": restricted}
            )
            if restricted:
                await self.child_repo.increment_token_versions_for_parent(user.id)
            user = await self._commit_and_refresh(user)
            logger.info(
                "Processing restriction updated",
                user_id=str(user.id),
                restricted=restricted,
            )
            return await self._to_user_response(user)
        except UserNotFoundError:
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to update processing restriction",
                error=str(e),
                user_id=str(user_id),
                exc_info=True,
            )
            raise DatabaseError(
                f"Failed to update processing restriction: {e}"
            ) from e

    async def delete_account(self, user_id: UUID) -> None:
        try:
            user = await self.user_repo.get_by_id(user_id)
            if not user:
                raise UserNotFoundError(f"User with id {user_id} not found")
            await self.user_repo.delete(user.id)
            await self._commit()
            logger.info("Parent account deleted", user_id=str(user_id))
        except UserNotFoundError:
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to delete parent account",
                error=str(e),
                user_id=str(user_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to delete parent account: {e}") from e
