import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any, AsyncGenerator
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.database import get_db
from app.api.dependencies.auth import (
    get_chat_access,
    get_current_user,
    get_current_user_uid,
)
from app.core.chat_access import ChatAccess
from app.services.child_token import get_child_token_service
from tests.mocks.mock_data import (
    mock_user_entity,
    mock_child_entity,
    mock_chat_session_entity,
    mock_message_entity,
    CHILD_ID,
    FIREBASE_UID,
    USER_ID,
)


MOCK_FIREBASE_UID = FIREBASE_UID
MOCK_USER_EMAIL = "parent@example.com"


@pytest.fixture(autouse=True)
def override_dependencies(request, mock_db_session):
    if request.node.get_closest_marker("db"):
        yield
        return

    async def _get_db():
        yield mock_db_session

    app.dependency_overrides[get_db] = _get_db

    async def _get_current_user():
        return {
            "uid": MOCK_FIREBASE_UID,
            "email": MOCK_USER_EMAIL,
            "email_verified": True,
            "name": "Test Parent",
        }

    app.dependency_overrides[get_current_user] = _get_current_user

    async def _get_current_user_uid():
        return MOCK_FIREBASE_UID

    app.dependency_overrides[get_current_user_uid] = _get_current_user_uid

    async def _get_chat_access():
        return ChatAccess(firebase_uid=MOCK_FIREBASE_UID)

    app.dependency_overrides[get_chat_access] = _get_chat_access

    yield

    app.dependency_overrides.clear()


@pytest.fixture
def mock_db_session():
    session = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.execute = AsyncMock()
    session.add = MagicMock()
    session.delete = MagicMock()
    session.refresh = AsyncMock()
    return session


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def mock_user_repo():
    repo = AsyncMock()
    repo.get_by_firebase_uid.return_value = mock_user_entity()
    repo.get_by_id.return_value = mock_user_entity()
    repo.get_by_email.return_value = None
    repo.create.return_value = mock_user_entity()
    repo.update.return_value = mock_user_entity()
    repo.delete.return_value = True
    return repo


@pytest.fixture
def mock_child_repo():
    repo = AsyncMock()
    repo.get_by_id.return_value = mock_child_entity()
    repo.get_by_parent_id.return_value = [mock_child_entity(), mock_child_entity()]
    repo.get_by_parent_and_name.return_value = None
    repo.create.return_value = mock_child_entity()
    repo.update.return_value = mock_child_entity()
    repo.delete.return_value = True
    return repo


@pytest.fixture
def mock_chat_session_repo():
    repo = AsyncMock()
    repo.get_by_id.return_value = mock_chat_session_entity()
    repo.get_by_child_id.return_value = [
        mock_chat_session_entity(),
        mock_chat_session_entity(),
    ]
    repo.get_by_child_id_paginated.return_value = (
        [mock_chat_session_entity(), mock_chat_session_entity()],
        2,
    )
    repo.get_active_by_child_id.return_value = mock_chat_session_entity()
    repo.create.return_value = mock_chat_session_entity()
    repo.update.return_value = mock_chat_session_entity()
    repo.delete.return_value = True
    return repo


@pytest.fixture
def mock_message_repo():
    messages = [mock_message_entity(), mock_message_entity()]
    repo = AsyncMock()
    repo.get_by_id.return_value = mock_message_entity()
    repo.get_by_chat_session_id.return_value = messages
    repo.get_page.return_value = messages
    repo.count_by_chat_session_id.return_value = 2
    repo.has_messages_before.return_value = False
    repo.create.return_value = mock_message_entity()
    repo.update.return_value = mock_message_entity()
    repo.delete.return_value = True
    return repo


@pytest.fixture
def mock_llm_service():
    with patch("app.services.llm.service.get_llm_service") as mock:
        llm_mock = AsyncMock()
        llm_mock.generate_response = AsyncMock(
            return_value=("Это тестовый ответ от LLM", 150)
        )
        mock.return_value = llm_mock
        yield mock


@pytest.fixture(autouse=True)
def patch_repositories(
    request,
    mock_user_repo,
    mock_child_repo,
    mock_chat_session_repo,
    mock_message_repo,
):
    if request.node.get_closest_marker("db"):
        yield
        return

    with (
        patch("app.services.auth.UserRepository", return_value=mock_user_repo),
        patch("app.services.parent.UserRepository", return_value=mock_user_repo),
        patch("app.services.parent.ChildRepository", return_value=mock_child_repo),
        patch(
            "app.api.dependencies.auth.ChildRepository",
            return_value=mock_child_repo,
        ),
        patch("app.services.chat.UserRepository", return_value=mock_user_repo),
        patch("app.services.chat.ChildRepository", return_value=mock_child_repo),
        patch(
            "app.services.chat.ChatSessionRepository",
            return_value=mock_chat_session_repo,
        ),
        patch("app.services.chat.MessageRepository", return_value=mock_message_repo),
    ):
        yield


async def _mock_llm_stream(*_args, **_kwargs):
    yield "Это "
    yield "тестовый "
    yield "ответ от LLM"


@pytest.fixture(autouse=True)
def patch_llm(request):
    if request.node.get_closest_marker("db"):
        yield
        return

    with patch("app.services.llm.service.LLMService") as MockLLMService:
        mock_llm = MagicMock()
        mock_llm.generate_response = AsyncMock(
            return_value=("Это тестовый ответ от LLM", 150)
        )
        mock_llm.stream_response = _mock_llm_stream
        mock_llm.generate_chat_metadata = AsyncMock(
            return_value={
                "chat_title": None,
                "parent_summary_delta": None,
                "safety_notes": None,
            }
        )
        MockLLMService.return_value = mock_llm
        yield


@pytest.fixture
def child_data() -> Dict[str, Any]:
    return {"name": "Анна", "grade": 5, "avatar_type": "fox"}


@pytest.fixture
def chat_message_data() -> Dict[str, Any]:
    return {
        "child_id": str(CHILD_ID),
        "message": "Привет! Помоги решить задачу",
        "session_id": None,
        "session_title": "Математика",
    }


@pytest.fixture
def use_real_chat_auth():
    """Отключает мок ChatAccess — проверяется реальный child/parent JWT."""
    app.dependency_overrides.pop(get_chat_access, None)
    yield


@pytest.fixture
def child_jwt_token() -> str:
    token, _ = get_child_token_service().create_token(
        CHILD_ID, USER_ID, token_version=0
    )
    return token


@pytest.fixture
def child_auth_headers(child_jwt_token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {child_jwt_token}"}


@pytest.fixture
def parent_firebase_auth_headers():
    """Реальный get_chat_access + мок Firebase verify (родительский путь)."""
    with patch(
        "app.api.dependencies.auth.verify_firebase_token",
        new_callable=AsyncMock,
    ) as mock_verify:
        mock_verify.return_value = {
            "uid": MOCK_FIREBASE_UID,
            "email": MOCK_USER_EMAIL,
            "email_verified": True,
            "name": "Test Parent",
        }
        yield {"Authorization": "Bearer firebase-parent-test-token"}
