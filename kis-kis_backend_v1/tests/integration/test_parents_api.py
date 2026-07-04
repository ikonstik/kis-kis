import pytest
from unittest.mock import patch, AsyncMock
from httpx import AsyncClient
from uuid import uuid4

from tests.mocks.mock_data import CHILD_ID, mock_child_entity
from app.core.exceptions import ChildNotFoundError


pytestmark = pytest.mark.integration


class TestParentsAPI:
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

    async def test_delete_child_success(self, client: AsyncClient):
        response = await client.delete(f"/api/v1/parents/children/{CHILD_ID}")
        assert response.status_code == 204
