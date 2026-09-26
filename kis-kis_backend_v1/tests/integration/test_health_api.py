from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def test_readiness_returns_ok_when_database_is_available(client: AsyncClient):
    connection = AsyncMock()
    context_manager = MagicMock()
    context_manager.__aenter__ = AsyncMock(return_value=connection)
    context_manager.__aexit__ = AsyncMock(return_value=None)
    mock_engine = MagicMock()
    mock_engine.connect.return_value = context_manager

    with patch("app.main.engine", mock_engine):
        response = await client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "up"}
    connection.execute.assert_awaited_once()


async def test_readiness_returns_503_when_database_is_unavailable(
    client: AsyncClient,
):
    context_manager = MagicMock()
    context_manager.__aenter__ = AsyncMock(side_effect=RuntimeError("DB down"))
    context_manager.__aexit__ = AsyncMock(return_value=None)
    mock_engine = MagicMock()
    mock_engine.connect.return_value = context_manager

    with patch("app.main.engine", mock_engine):
        response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "unavailable",
        "database": "down",
    }
