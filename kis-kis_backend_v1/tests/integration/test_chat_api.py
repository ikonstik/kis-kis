import json

import pytest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from httpx import AsyncClient

from tests.integration.conftest import MOCK_FIREBASE_UID, MOCK_USER_EMAIL
from tests.mocks.mock_data import CHILD_ID, SESSION_ID


pytestmark = pytest.mark.integration


class TestChatAPI:
    async def test_create_chat_session_success(self, client: AsyncClient):
        response = await client.post(
            f"/api/v1/chat/sessions?child_id={CHILD_ID}",
            json={"title": "Математика", "subject": "algebra"},
        )
        assert response.status_code == 201

    async def test_get_chat_sessions_success(self, client: AsyncClient):
        response = await client.get(
            f"/api/v1/chat/sessions/{CHILD_ID}", params={"limit": 10, "offset": 0}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["sessions"]) == 2
        assert data["limit"] == 10
        assert data["has_more"] is False

    async def test_send_message_success(self, client: AsyncClient, chat_message_data):
        response = await client.post("/api/v1/chat/messages", json=chat_message_data)
        assert response.status_code == 200
        data = response.json()
        assert data["reply"] == "Это тестовый ответ от LLM"
        assert data["model_used"] == "gigachat"

    async def test_delete_session_success(self, client: AsyncClient):
        response = await client.delete(
            f"/api/v1/chat/sessions/{SESSION_ID}",
            params={"child_id": str(CHILD_ID)},
        )
        assert response.status_code == 204

    async def test_get_messages_success(self, client: AsyncClient):
        response = await client.get(
            f"/api/v1/chat/messages/{SESSION_ID}/{CHILD_ID}",
            params={"limit": 50},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["messages"]) == 2
        assert data["limit"] == 50
        assert data["has_more"] is False
        assert data["next_before_id"] is None

    async def test_send_message_stream_success(
        self, client: AsyncClient, chat_message_data
    ):
        async with client.stream(
            "POST",
            "/api/v1/chat/messages/stream",
            json=chat_message_data,
        ) as response:
            assert response.status_code == 200
            assert "text/event-stream" in response.headers.get("content-type", "")

            chunks: list[str] = []
            done_payload = None
            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                payload = json.loads(line.removeprefix("data: "))
                if payload.get("done"):
                    done_payload = payload
                elif payload.get("content"):
                    chunks.append(payload["content"])

            assert "".join(chunks) == "Это тестовый ответ от LLM"
            assert done_payload is not None
            assert done_payload["session_id"] is not None
            assert done_payload["model_used"] == "gigachat"


class TestChatAPIWithParentFirebase:
    async def test_send_message_with_parent_firebase_token(
        self,
        client: AsyncClient,
        use_real_chat_auth,
        parent_firebase_auth_headers,
        chat_message_data,
    ):
        response = await client.post(
            "/api/v1/chat/messages",
            json=chat_message_data,
            headers=parent_firebase_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["reply"] == "Это тестовый ответ от LLM"
        assert data["model_used"] == "gigachat"
        assert data["session_id"] is not None


class TestChatAPIWithChildJWT:
    async def test_send_message_with_child_jwt(
        self,
        client: AsyncClient,
        use_real_chat_auth,
        child_auth_headers,
        chat_message_data,
    ):
        response = await client.post(
            "/api/v1/chat/messages",
            json=chat_message_data,
            headers=child_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["reply"] == "Это тестовый ответ от LLM"
        assert data["model_used"] == "gigachat"
        assert data["session_id"] is not None

    async def test_get_messages_with_child_jwt(
        self,
        client: AsyncClient,
        use_real_chat_auth,
        child_auth_headers,
    ):
        response = await client.get(
            f"/api/v1/chat/messages/{SESSION_ID}/{CHILD_ID}",
            headers=child_auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["messages"]) == 2
        assert data["has_more"] is False

    async def test_send_message_child_jwt_wrong_child_id_forbidden(
        self,
        client: AsyncClient,
        use_real_chat_auth,
        child_auth_headers,
    ):
        response = await client.post(
            "/api/v1/chat/messages",
            json={
                "child_id": str(uuid4()),
                "message": "Привет!",
                "session_id": None,
            },
            headers=child_auth_headers,
        )
        assert response.status_code == 403
        assert "not valid for this child profile" in response.json()["detail"]

    async def test_send_message_invalid_child_jwt_unauthorized(
        self,
        client: AsyncClient,
        use_real_chat_auth,
        chat_message_data,
    ):
        response = await client.post(
            "/api/v1/chat/messages",
            json=chat_message_data,
            headers={"Authorization": "Bearer invalid-token"},
        )
        assert response.status_code == 401
