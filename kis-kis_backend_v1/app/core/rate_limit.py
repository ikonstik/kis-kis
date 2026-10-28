import hashlib

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.services.child_token import (
    ChildTokenError,
    get_child_token_service,
    is_child_token,
)
from app.services.parent_token import (
    ParentTokenError,
    get_parent_token_service,
    is_parent_token,
)


def get_client_ip_key(request: Request) -> str:
    if request.client and request.client.host:
        return get_remote_address(request)
    return "anonymous"


def get_parent_user_key(request: Request) -> str:
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
        if is_parent_token(token):
            try:
                claims = get_parent_token_service().decode_token(token)
                return f"parent:{claims.user_id}"
            except ParentTokenError:
                pass
        if token and not is_child_token(token):
            token_hash = hashlib.sha256(token.encode()).hexdigest()[:16]
            return f"parent:{token_hash}"
    return get_client_ip_key(request)


def get_chat_rate_limit_key(request: Request) -> str:
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
        if is_child_token(token):
            try:
                claims = get_child_token_service().decode_token(token)
                return f"child:{claims.child_id}"
            except ChildTokenError:
                pass

    return get_client_ip_key(request)


limiter = Limiter(key_func=get_client_ip_key)
