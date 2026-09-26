import json
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from httpx import AsyncClient

from app.services.assignment import AssignmentService
from app.services.chat import ChatService
from app.core.exceptions import AssignmentSkipNotAllowedError
from app.services.child_token import get_child_token_service
from tests.mocks.mock_data import (
    CHILD_ID,
    SESSION_ID,
    USER_ID,
    mock_chat_session_entity,
)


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

    async def test_send_assignment_answer_uses_assignment_service(
        self,
        client: AsyncClient,
        mock_chat_session_repo,
        chat_message_data,
    ):
        assignment_session = mock_chat_session_entity()
        assignment_session.kind = "assignment"
        mock_chat_session_repo.get_by_id.return_value = assignment_session
        request_body = {
            **chat_message_data,
            "session_id": str(assignment_session.id),
            "session_title": None,
        }

        with patch.object(
            AssignmentService,
            "submit_answer",
            new=AsyncMock(
                return_value=(
                    "Верно! +1 ★",
                    assignment_session.id,
                    {
                        "stars_earned": 1,
                        "attempts": 0,
                        "can_skip": False,
                        "task_position": 2,
                        "tasks_total": 3,
                    },
                )
            ),
        ) as submit:
            response = await client.post(
                "/api/v1/chat/messages",
                json=request_body,
            )

        assert response.status_code == 200
        assert response.json()["reply"] == "Верно! +1 ★"
        assert response.json()["attempts"] == 0
        assert response.json()["can_skip"] is False
        assert response.json()["task_position"] == 2
        assert response.json()["tasks_total"] == 3
        submit.assert_awaited_once()

    async def test_assignment_stream_includes_progress_metadata(
        self,
        client: AsyncClient,
        mock_chat_session_repo,
        chat_message_data,
    ):
        assignment_session = mock_chat_session_entity()
        assignment_session.kind = "assignment"
        mock_chat_session_repo.get_by_id.return_value = assignment_session
        request_body = {
            **chat_message_data,
            "session_id": str(assignment_session.id),
            "session_title": None,
        }
        metadata = {
            "stars_earned": 0,
            "attempts": 3,
            "can_skip": True,
            "task_position": 1,
            "tasks_total": 3,
        }
        with patch.object(
            AssignmentService,
            "submit_answer",
            new=AsyncMock(
                return_value=("Попробуй ещё раз.", assignment_session.id, metadata)
            ),
        ):
            async with client.stream(
                "POST",
                "/api/v1/chat/messages/stream",
                json=request_body,
            ) as response:
                payloads = [
                    json.loads(line.removeprefix("data: "))
                    async for line in response.aiter_lines()
                    if line.startswith("data: ")
                ]

        done = next(payload for payload in payloads if payload["done"])
        assert done["attempts"] == 3
        assert done["can_skip"] is True
        assert done["task_position"] == 1
        assert done["tasks_total"] == 3

    async def test_get_assignment_progress_after_reload(self, client: AsyncClient):
        assignment_id = uuid4()
        task_id = uuid4()
        progress = {
            "assignment_id": assignment_id,
            "session_id": SESSION_ID,
            "status": "open",
            "current_task": {
                "id": task_id,
                "position": 1,
                "prompt": "Сколько будет 2 + 2?",
                "status": "pending",
                "attempts": 3,
                "can_skip": True,
                "stars": 1,
            },
            "task_position": 1,
            "tasks_total": 3,
            "tasks_correct": 0,
            "tasks_skipped": 0,
            "stars_awarded": 0,
        }
        with patch.object(
            ChatService,
            "get_assignment_progress",
            new=AsyncMock(return_value=progress),
        ):
            response = await client.get(
                f"/api/v1/chat/assignments/{SESSION_ID}/progress",
                params={"child_id": str(CHILD_ID)},
            )

        assert response.status_code == 200
        assert response.json()["current_task"]["can_skip"] is True
        assert response.json()["current_task"]["attempts"] == 3

    async def test_skip_assignment_returns_explanation_and_progress(
        self, client: AsyncClient
    ):
        progress = {
            "assignment_id": uuid4(),
            "session_id": SESSION_ID,
            "status": "completed",
            "current_task": None,
            "task_position": None,
            "tasks_total": 1,
            "tasks_correct": 0,
            "tasks_skipped": 1,
            "stars_awarded": 0,
        }
        with patch.object(
            ChatService,
            "skip_assignment_task",
            new=AsyncMock(
                return_value=(
                    "Задание пропущено. Сложи числа по шагам.",
                    progress,
                    {"stars_earned": 0},
                )
            ),
        ):
            response = await client.post(
                f"/api/v1/chat/assignments/{SESSION_ID}/skip",
                json={"child_id": str(CHILD_ID)},
            )

        assert response.status_code == 200
        assert response.json()["progress"]["tasks_skipped"] == 1
        assert response.json()["progress"]["stars_awarded"] == 0

    async def test_skip_assignment_too_early_returns_conflict(
        self, client: AsyncClient
    ):
        with patch.object(
            ChatService,
            "skip_assignment_task",
            new=AsyncMock(
                side_effect=AssignmentSkipNotAllowedError(
                    "Task can only be skipped after 3 incorrect attempts"
                )
            ),
        ):
            response = await client.post(
                f"/api/v1/chat/assignments/{SESSION_ID}/skip",
                json={"child_id": str(CHILD_ID)},
            )

        assert response.status_code == 409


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

    async def test_send_message_revoked_child_jwt_rejected(
        self,
        client: AsyncClient,
        use_real_chat_auth,
        chat_message_data,
    ):
        token, _ = get_child_token_service().create_token(
            CHILD_ID, USER_ID, token_version=1
        )

        response = await client.post(
            "/api/v1/chat/messages",
            json=chat_message_data,
            headers={"Authorization": f"Bearer {token}"},
        )

        assert response.status_code == 401
        assert response.json()["detail"] == "Child session is no longer valid"
