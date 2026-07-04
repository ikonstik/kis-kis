import pytest
from httpx import AsyncClient

from tests.mocks.mock_data import FIREBASE_UID, USER_ID, mock_user_entity

pytestmark = pytest.mark.integration


class TestAuthAPI:
    async def test_get_me_existing_user(
        self, client: AsyncClient, mock_user_repo
    ):
        user = mock_user_entity()
        mock_user_repo.get_by_firebase_uid.return_value = user

        response = await client.get("/api/v1/auth/me")

        assert response.status_code == 200
        data = response.json()
        assert data["firebase_uid"] == FIREBASE_UID
        assert data["email"] == user.email
        assert data["id"] == str(USER_ID)
        mock_user_repo.create.assert_not_called()

    async def test_get_me_creates_new_user(
        self, client: AsyncClient, mock_user_repo
    ):
        mock_user_repo.get_by_firebase_uid.return_value = None
        mock_user_repo.create.return_value = mock_user_entity()

        response = await client.get("/api/v1/auth/me")

        assert response.status_code == 200
        data = response.json()
        assert data["firebase_uid"] == FIREBASE_UID
        mock_user_repo.create.assert_called_once()

    async def test_verify_token_success(self, client: AsyncClient):
        response = await client.get("/api/v1/auth/verify")

        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True
        assert data["uid"] == FIREBASE_UID
