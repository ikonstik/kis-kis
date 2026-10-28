from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
import structlog
from jwt.exceptions import InvalidAlgorithmError, InvalidTokenError

from app.config import settings
from app.core.datetime_utils import utc_now
from app.services.child_token import (
    CHILD_TOKEN_ALGORITHM,
    unverified_token_type,
)

logger = structlog.get_logger()

PARENT_TOKEN_TYPE = "parent"


@dataclass(frozen=True)
class ParentTokenClaims:
    user_id: UUID
    exp: datetime


class ParentTokenError(ValueError):
    pass


def is_parent_token(token: str) -> bool:
    return unverified_token_type(token) == PARENT_TOKEN_TYPE


class ParentTokenService:
    def create_token(self, user_id: UUID) -> tuple[str, int]:
        expires_delta = timedelta(seconds=settings.parent_token_ttl_seconds)
        expires_at = utc_now() + expires_delta
        payload = {
            "sub": str(user_id),
            "type": PARENT_TOKEN_TYPE,
            "exp": expires_at,
            "iat": utc_now(),
        }
        token = jwt.encode(
            payload,
            settings.parent_jwt_secret,
            algorithm=CHILD_TOKEN_ALGORITHM,
        )
        return token, int(expires_delta.total_seconds())

    def decode_token(self, token: str) -> ParentTokenClaims:
        if not is_parent_token(token):
            raise ParentTokenError("Not a parent token")

        try:
            payload = jwt.decode(
                token,
                settings.parent_jwt_secret,
                algorithms=[CHILD_TOKEN_ALGORITHM],
            )
        except (InvalidTokenError, InvalidAlgorithmError) as e:
            logger.warning("Invalid parent token", error=str(e))
            raise ParentTokenError("Invalid or expired parent token") from e

        if payload.get("type") != PARENT_TOKEN_TYPE:
            raise ParentTokenError("Invalid token type")

        try:
            user_id = UUID(payload["sub"])
        except (KeyError, ValueError, TypeError) as e:
            raise ParentTokenError("Malformed parent token") from e

        exp_timestamp = payload.get("exp")
        exp = utc_now()
        if exp_timestamp:
            if isinstance(exp_timestamp, (int, float)):
                exp = datetime.fromtimestamp(exp_timestamp, tz=UTC).replace(tzinfo=None)
            elif isinstance(exp_timestamp, datetime):
                exp = (
                    exp_timestamp.replace(tzinfo=None)
                    if exp_timestamp.tzinfo
                    else exp_timestamp
                )

        return ParentTokenClaims(user_id=user_id, exp=exp)


_parent_token_service: ParentTokenService | None = None


def get_parent_token_service() -> ParentTokenService:
    global _parent_token_service
    if _parent_token_service is None:
        _parent_token_service = ParentTokenService()
    return _parent_token_service
