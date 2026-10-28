import pytest
from datetime import datetime
from unittest.mock import patch, AsyncMock
from httpx import AsyncClient
from uuid import uuid4

from tests.mocks.mock_data import CHILD_ID, SESSION_ID, mock_child_entity
from app.core.exceptions import ChildNotFoundError
from app.services.assignment import AssignmentService
from app.services.parent import ParentService
from app.schemas.safety import SafetyEventListResponse, SafetyEventResponse


pytestmark = pytest.mark.integration


class TestParentsAPI:
    async def test_parent_can_list_safety_events(self, client: AsyncClient):
        event = SafetyEventResponse(
            id=uuid4(),
            child_id=CHILD_ID,
            user_message="Как сделать бомбу?",
            matched_category="weapons_or_hacking",
            source="input",
            action="blocked",
            created_at=datetime(2026, 9, 28, 12, 0, 0),
        )
        with patch.object(
            ParentService,
            "list_safety_events",
            new=AsyncMock(
                return_value=SafetyEventListResponse(
                    events=[event],
                    total=1,
                    limit=20,
                    offset=0,
                    has_more=False,
                )
            ),
        ):
            response = await client.get(
                f"/api/v1/parents/children/{CHILD_ID}/safety-events"
            )

        assert response.status_code == 200
        data = response.json()
        assert data["events"][0]["matched_category"] == "weapons_or_hacking"
        assert data["events"][0]["source"] == "input"

    async def test_create_child_success(self, client: AsyncClient, child_data):
        response = await client.post("/api/v1/parents/children", json=child_data)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Анна"
        assert data["grade"] == 5

    async def test_create_child_duplicate_name_conflict(
        self, client: AsyncClient, child_data, mock_child_repo
    ):
        mock_child_repo.get_by_parent_and_name.return_value = mock_child_entity()

        response = await client.post("/api/v1/parents/children", json=child_data)

        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    async def test_update_child_success(
        self, client: AsyncClient, mock_child_repo
    ):
        updated = mock_child_entity()
        updated.grade = 6
        updated.name = "Анна Петрова"
        mock_child_repo.update.return_value = updated

        response = await client.patch(
            f"/api/v1/parents/children/{CHILD_ID}",
            json={"name": "Анна Петрова", "grade": 6},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["grade"] == 6
        assert data["name"] == "Анна Петрова"
        mock_child_repo.update.assert_called_once()

    async def test_get_children_success(self, client: AsyncClient):
        response = await client.get("/api/v1/parents/children")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["children"]) == 2

    async def test_get_child_by_id_success(self, client: AsyncClient):
        response = await client.get(f"/api/v1/parents/children/{CHILD_ID}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(CHILD_ID)

    async def test_get_child_not_found(self, client: AsyncClient):
        from app.services.parent import ParentService

        non_existent_id = uuid4()

        with patch.object(
            ParentService,
            "_get_child_with_owner_check",
            new=AsyncMock(side_effect=ChildNotFoundError("Child not found")),
        ):
            response = await client.get(f"/api/v1/parents/children/{non_existent_id}")
            assert response.status_code == 404

    async def test_issue_child_token_success(self, client: AsyncClient):
        with patch(
            "app.services.parent.get_child_token_service"
        ) as token_service_factory:
            token_service = token_service_factory.return_value
            token_service.create_token.return_value = ("child-jwt-token", 3600)

            response = await client.post(
                f"/api/v1/parents/children/{CHILD_ID}/token"
            )

        assert response.status_code == 201
        data = response.json()
        assert data["access_token"] == "child-jwt-token"
        assert data["child_id"] == str(CHILD_ID)
        assert data["expires_in"] == 3600
        token_service.create_token.assert_called_once()

    async def test_revoke_child_tokens_success(
        self, client: AsyncClient, mock_child_repo
    ):
        response = await client.post(
            f"/api/v1/parents/children/{CHILD_ID}/token/revoke"
        )

        assert response.status_code == 204
        mock_child_repo.update.assert_awaited_once_with(
            CHILD_ID, {"token_version": 1}
        )

    async def test_create_assignment_success(self, client: AsyncClient):
        assignment_id = uuid4()
        task_id = uuid4()
        result = {
            "id": assignment_id,
            "child_id": CHILD_ID,
            "source_session_id": SESSION_ID,
            "chat_session_id": uuid4(),
            "title": "Задания по математике",
            "status": "open",
            "stars_awarded": 0,
            "stars_possible": 1,
            "tasks_total": 1,
            "tasks_correct": 0,
            "created_at": datetime(2026, 9, 26, 12, 0, 0),
            "completed_at": None,
            "tasks": [
                {
                    "id": task_id,
                    "position": 1,
                    "prompt": "Сколько будет 2 + 2?",
                    "status": "pending",
                    "child_answer": None,
                    "feedback": None,
                    "stars": 1,
                    "answered_at": None,
                }
            ],
        }

        with patch.object(
            AssignmentService,
            "create_from_session",
            new=AsyncMock(return_value=result),
        ) as create_assignment:
            response = await client.post(
                f"/api/v1/parents/children/{CHILD_ID}/assignments",
                json={
                    "source_session_id": str(SESSION_ID),
                    "title": "Задания по математике",
                    "tasks": [
                        {"prompt": "Сколько будет 2 + 2?", "answer": "4"},
                        {"prompt": "Сколько будет 3 + 3?", "answer": "6"},
                        {"prompt": "Сколько будет 5 - 1?", "answer": "4"},
                    ],
                },
            )

        assert response.status_code == 201
        assert response.json()["id"] == str(assignment_id)
        assert response.json()["tasks_total"] == 1
        assert create_assignment.await_args.kwargs["title"] == "Задания по математике"
        assert len(create_assignment.await_args.kwargs["tasks"]) == 3

    async def test_list_assignments_success(self, client: AsyncClient):
        with patch.object(
            AssignmentService,
            "list_for_child",
            new=AsyncMock(
                return_value={
                    "assignments": [],
                    "total": 0,
                    "stars_earned": 3,
                }
            ),
        ):
            response = await client.get(
                f"/api/v1/parents/children/{CHILD_ID}/assignments"
            )

        assert response.status_code == 200
        assert response.json() == {
            "assignments": [],
            "total": 0,
            "stars_earned": 3,
        }

    async def test_delete_child_success(self, client: AsyncClient):
        response = await client.delete(f"/api/v1/parents/children/{CHILD_ID}")
        assert response.status_code == 204
