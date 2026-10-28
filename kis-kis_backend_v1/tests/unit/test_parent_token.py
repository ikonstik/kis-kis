from uuid import uuid4

import pytest

from app.services.child_token import get_child_token_service, is_child_token
from app.services.parent_token import (
    ParentTokenError,
    get_parent_token_service,
    is_parent_token,
)

pytestmark = pytest.mark.unit


def test_create_and_decode_parent_token():
    user_id = uuid4()
    token, expires_in = get_parent_token_service().create_token(user_id)

    assert expires_in > 0
    claims = get_parent_token_service().decode_token(token)
    assert claims.user_id == user_id
    assert is_parent_token(token) is True
    assert is_child_token(token) is False


def test_child_token_is_not_parent_token():
    token, _ = get_child_token_service().create_token(uuid4(), uuid4(), 0)
    assert is_parent_token(token) is False
    with pytest.raises(ParentTokenError, match="Not a parent token"):
        get_parent_token_service().decode_token(token)
