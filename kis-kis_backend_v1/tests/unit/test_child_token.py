from uuid import uuid4

import pytest

from app.services.child_token import (
    ChildTokenError,
    get_child_token_service,
    is_child_token,
)

pytestmark = pytest.mark.unit


def test_create_and_decode_child_token():
    child_id = uuid4()
    parent_id = uuid4()
    service = get_child_token_service()

    token, expires_in = service.create_token(child_id, parent_id, token_version=3)

    assert expires_in > 0
    claims = service.decode_token(token)
    assert claims.child_id == child_id
    assert claims.parent_id == parent_id
    assert claims.token_version == 3


def test_invalid_token_raises():
    service = get_child_token_service()
    with pytest.raises(ChildTokenError):
        service.decode_token("not-a-valid-token")


def test_firebase_like_token_is_not_child_token():
    # Header alg=RS256 (Firebase-style), not our HS256 child tokens
    firebase_style = (
        "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9."
        "eyJ1aWQiOiJwYXJlbnQifQ."
        "signature"
    )
    assert is_child_token(firebase_style) is False
    with pytest.raises(ChildTokenError, match="Not a child token"):
        get_child_token_service().decode_token(firebase_style)
