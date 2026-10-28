import os

os.environ.setdefault(
    "CHILD_TOKEN_SECRET", "test-secret-key-for-pytest-only-32bytes-min"
)
os.environ.setdefault(
    "PARENT_TOKEN_SECRET", "test-parent-secret-key-for-pytest-32b-min"
)
os.environ.setdefault("CHAT_RATE_LIMIT", "1000/minute")

import pytest
from unittest.mock import AsyncMock, patch

from tests.mocks.mock_data import (
    mock_user,
    mock_child,
    mock_chat_session,
    mock_message,
    mock_user_entity,
    mock_child_entity,
    mock_chat_session_entity,
    mock_message_entity,
    mock_child_list,
    mock_session_list,
    mock_message_list,
)


@pytest.fixture
def mock_user_repository():
    repo = AsyncMock()
    repo.get_by_id.return_value = mock_user_entity()
    repo.get_by_email.return_value = None
    repo.create.return_value = mock_user_entity()
    repo.update.return_value = mock_user_entity()
    repo.delete.return_value = True
    return repo


@pytest.fixture
def mock_child_repository():
    repo = AsyncMock()
    repo.get_by_id.return_value = mock_child_entity()
    repo.get_by_parent_id.return_value = mock_child_list(count=2)
    repo.get_by_parent_and_name.return_value = None
    repo.create.return_value = mock_child_entity()
    repo.update.return_value = mock_child_entity()
    repo.delete.return_value = True
    repo.increment_token_versions_for_parent = AsyncMock()
    return repo


@pytest.fixture
def mock_chat_session_repository():
    repo = AsyncMock()
    repo.get_by_id.return_value = mock_chat_session_entity()
    repo.get_by_child_id.return_value = mock_session_list(count=2)
    repo.get_active_by_child_id.return_value = mock_chat_session_entity()
    repo.create.return_value = mock_chat_session_entity()
    repo.update.return_value = mock_chat_session_entity()
    repo.delete.return_value = True
    return repo


@pytest.fixture
def mock_message_repository():
    repo = AsyncMock()
    repo.get_by_id.return_value = mock_message_entity()
    repo.get_by_chat_session_id.return_value = mock_message_list(count=2)
    repo.create.return_value = mock_message_entity()
    repo.update.return_value = mock_message_entity()
    repo.delete.return_value = True
    return repo


@pytest.fixture
def mock_prefilter_hit_repository():
    repo = AsyncMock()
    repo.create.return_value = AsyncMock()
    repo.delete_expired = AsyncMock(return_value=0)
    repo.delete_by_child = AsyncMock(return_value=0)
    return repo


@pytest.fixture
def mock_db_session():
    """Создаёт мок для сессии БД."""
    session = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.begin = AsyncMock()
    return session


@pytest.fixture
def mock_auth_service(mock_user_repository, mock_db_session):
    with patch("app.services.auth.UserRepository", return_value=mock_user_repository):
        from app.services.auth import AuthService

        service = AuthService(mock_db_session)
        service.user_repo = mock_user_repository
        service.consent_repo = AsyncMock()
        service.consent_repo.upsert = AsyncMock()
        service.consent_repo.list_by_user = AsyncMock(return_value=[])
        yield service


@pytest.fixture
def mock_parent_service(mock_user_repository, mock_child_repository, mock_db_session):
    with (
        patch("app.services.parent.UserRepository", return_value=mock_user_repository),
        patch(
            "app.services.parent.ChildRepository", return_value=mock_child_repository
        ),
    ):
        from app.services.parent import ParentService

        service = ParentService(mock_db_session)
        service.user_repo = mock_user_repository
        service.child_repo = mock_child_repository
        service.consent_repo = AsyncMock()
        service.consent_repo.upsert = AsyncMock()
        service.consent_repo.list_by_user = AsyncMock(return_value=[])
        service._get_parent = AsyncMock(return_value=mock_user_entity())
        service._get_child_with_owner_check = AsyncMock(
            return_value=mock_child_entity()
        )
        yield service


@pytest.fixture
def mock_chat_service(
    mock_user_repository,
    mock_child_repository,
    mock_chat_session_repository,
    mock_message_repository,
    mock_prefilter_hit_repository,
    mock_db_session,
):
    with (
        patch("app.services.chat.UserRepository", return_value=mock_user_repository),
        patch("app.services.chat.ChildRepository", return_value=mock_child_repository),
        patch(
            "app.services.chat.ChatSessionRepository",
            return_value=mock_chat_session_repository,
        ),
        patch(
            "app.services.chat.MessageRepository", return_value=mock_message_repository
        ),
        patch(
            "app.services.chat.PrefilterHitRepository",
            return_value=mock_prefilter_hit_repository,
        ),
    ):
        from app.services.chat import ChatService

        service = ChatService(mock_db_session)
        service.user_repo = mock_user_repository
        service.child_repo = mock_child_repository
        service.session_repo = mock_chat_session_repository
        service.message_repo = mock_message_repository
        service.prefilter_hit_repo = mock_prefilter_hit_repository
        service._verify_child_access = AsyncMock(return_value=mock_child_entity())
        service._ensure_child_processing_allowed = AsyncMock()
        service.get_child_by_id = AsyncMock(return_value=mock_child_entity())
        service.get_conversation_history = AsyncMock(
            return_value=[mock_message_entity()]
        )
        yield service


@pytest.fixture
def mock_llm_service():
    service = AsyncMock()
    service.generate_response = AsyncMock(return_value=("Моковый ответ от LLM", 150))
    service.stream_response = AsyncMock()
    return service


@pytest.fixture
def user_data():
    return mock_user()


@pytest.fixture
def child_data():
    return mock_child()


@pytest.fixture
def chat_session_data():
    return mock_chat_session()


@pytest.fixture
def message_data():
    return mock_message()


@pytest.fixture
def chat_request_data():
    from tests.mocks.mock_data import mock_chat_request

    return mock_chat_request()
