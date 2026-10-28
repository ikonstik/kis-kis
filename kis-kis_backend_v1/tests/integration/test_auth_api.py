from unittest.mock import patch

import pytest
from httpx import AsyncClient

from app.core.exceptions import EmailAlreadyExistsError, InvalidCredentialsError
from app.schemas.user import UserResponse
from tests.mocks.mock_data import USER_ID, mock_user_entity

pytestmark = pytest.mark.integration


class TestAuthAPI:
    async def test_get_me_existing_user(
        self, client: AsyncClient, mock_user_repo
    ):
        user = mock_user_entity()
        mock_user_repo.get_by_id.return_value = user

        response = await client.get("/api/v1/auth/me")

        assert response.status_code == 200
        data = response.json()
        assert data["email"] == user.email
        assert data["id"] == str(USER_ID)
        assert "password_hash" not in data
        mock_user_repo.create.assert_not_called()

    async def test_verify_token_success(self, client: AsyncClient):
        response = await client.get("/api/v1/auth/verify")

        assert response.status_code == 200
        data = response.json()
        assert data["valid"] is True
        assert data["uid"] == str(USER_ID)

    async def test_register_success(self, client: AsyncClient, mock_user_repo):
        user = mock_user_entity()
        mock_user_repo.get_by_email.return_value = None
        mock_user_repo.create.return_value = user

        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "parent@example.com",
                "password": "secret12",
                "parent_consent": True,
                "legal_rep_consent": True,
                "journal_consent": False,
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["access_token"]
        assert data["token_type"] == "bearer"
        assert data["user"]["id"] == str(USER_ID)
        mock_user_repo.create.assert_called_once()

    async def test_register_requires_parent_consent(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "parent@example.com", "password": "secret12"},
        )
        assert response.status_code == 422

        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "parent@example.com",
                "password": "secret12",
                "parent_consent": True,
                "legal_rep_consent": False,
            },
        )
        assert response.status_code == 422

        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "parent@example.com",
                "password": "secret12",
                "parent_consent": False,
            },
        )
        assert response.status_code == 422

    async def test_register_duplicate_email(self, client: AsyncClient):
        with patch(
            "app.services.auth.AuthService.register",
            side_effect=EmailAlreadyExistsError("Этот email уже зарегистрирован"),
        ):
            response = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": "parent@example.com",
                    "password": "secret12",
                    "parent_consent": True,
                    "legal_rep_consent": True,
                },
            )

        assert response.status_code == 409
        assert response.json()["detail"] == "Этот email уже зарегистрирован"

    async def test_login_success(self, client: AsyncClient):
        user = UserResponse.model_validate(mock_user_entity())
        with patch(
            "app.services.auth.AuthService.login",
            return_value=(user, "parent-jwt", 3600),
        ):
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "parent@example.com", "password": "secret12"},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["access_token"] == "parent-jwt"
        assert data["user"]["email"] == "parent@example.com"

    async def test_login_invalid_credentials(self, client: AsyncClient):
        with patch(
            "app.services.auth.AuthService.login",
            side_effect=InvalidCredentialsError("Неверный email или пароль"),
        ):
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": "parent@example.com", "password": "wrong-password"},
            )

        assert response.status_code == 401
        assert response.json()["detail"] == "Неверный email или пароль"
