from unittest.mock import MagicMock

import pytest
from fastapi import Request

from app.core.rate_limit import (
    get_chat_rate_limit_key,
    get_client_ip_key,
    get_firebase_user_key,
)


def _make_request(
    *,
    host: str = "127.0.0.1",
    authorization: str | None = None,
) -> Request:
    request = MagicMock(spec=Request)
    request.client = MagicMock()
    request.client.host = host
    request.headers = {}
    if authorization:
        request.headers["Authorization"] = authorization
    return request


def test_get_client_ip_key():
    assert get_client_ip_key(_make_request(host="10.0.0.5")) == "10.0.0.5"


def test_get_firebase_user_key_uses_token_hash():
    key = get_firebase_user_key(
        _make_request(authorization="Bearer firebase-token-abc")
    )
    assert key.startswith("firebase:")


def test_get_firebase_user_key_falls_back_to_ip():
    assert get_firebase_user_key(_make_request()) == "127.0.0.1"


def test_get_chat_rate_limit_key_falls_back_to_ip_without_token():
    assert get_chat_rate_limit_key(_make_request()) == "127.0.0.1"
