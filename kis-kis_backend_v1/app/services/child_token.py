from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
import structlog
from jwt.exceptions import InvalidAlgorithmError, InvalidTokenError

from app.config import settings
from app.core.datetime_utils import utc_now

logger = structlog.get_logger()

CHILD_TOKEN_TYPE = "child"
CHILD_TOKEN_ALGORITHM = "HS256"


@dataclass(frozen=True)
class ChildTokenClaims:
    child_id: UUID
    parent_id: UUID
    token_version: int
    exp: datetime


class ChildTokenError(ValueError):
    pass


def unverified_token_type(token: str) -> str | None:
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != CHILD_TOKEN_ALGORITHM:
            return None
        payload = jwt.decode(token, options={"verify_signature": False})
    except InvalidTokenError:
        return None
    token_type = payload.get("type")
    return token_type if isinstance(token_type, str) else None


def is_child_token(token: str) -> bool:
    return unverified_token_type(token) == CHILD_TOKEN_TYPE


class ChildTokenService:
    def create_token(
        self, child_id: UUID, parent_id: UUID, token_version: int
    ) -> tuple[str, int]:
        expires_delta = timedelta(seconds=settings.child_token_ttl_seconds)
        expires_at = utc_now() + expires_delta
        payload = {
            "sub": str(child_id),
            "parent_id": str(parent_id),
            "type": CHILD_TOKEN_TYPE,
            "ver": token_version,
            "exp": expires_at,
            "iat": utc_now(),
        }
        token = jwt.encode(
            payload,
            settings.child_token_secret,
            algorithm=CHILD_TOKEN_ALGORITHM,
        )
        return token, int(expires_delta.total_seconds())

    def decode_token(self, token: str) -> ChildTokenClaims:
        if not is_child_token(token):
            raise ChildTokenError("Not a child token")

        try:
            payload = jwt.decode(
                token,
                settings.child_token_secret,
                algorithms=[CHILD_TOKEN_ALGORITHM],
            )
        except (InvalidTokenError, InvalidAlgorithmError) as e:
            logger.warning("Invalid child token", error=str(e))
            raise ChildTokenError("Invalid or expired child token") from e

        if payload.get("type") != CHILD_TOKEN_TYPE:
            raise ChildTokenError("Invalid token type")

        try:
            child_id = UUID(payload["sub"])
            parent_id = UUID(payload["parent_id"])
            token_version = int(payload.get("ver", 0))
            if token_version < 0:
                raise ValueError("Negative token version")
        except (KeyError, ValueError, TypeError) as e:
            raise ChildTokenError("Malformed child token") from e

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

        return ChildTokenClaims(
            child_id=child_id,
            parent_id=parent_id,
            token_version=token_version,
            exp=exp,
        )


_child_token_service: ChildTokenService | None = None


def get_child_token_service() -> ChildTokenService:
    global _child_token_service
    if _child_token_service is None:
        _child_token_service = ChildTokenService()
    return _child_token_service
