import pytest
from unittest.mock import AsyncMock
from uuid import uuid4

from app.core.chat_access import ChatAccess
from app.core.exceptions import (
    UserNotFoundError,
    ChildNotFoundError,
    DuplicateChildError,
)
from app.schemas.child import ChildCreate, ChildUpdate
from app.schemas.chat_session import ChatSessionCreate
from app.schemas.message import MessageCreate
from tests.mocks.mock_data import (
    CHILD_ID,
    SESSION_ID,
    FIREBASE_UID,
    mock_user,
    mock_user_entity,
    mock_child_entity,
    mock_chat_session_entity,
    mock_message_entity,
)

pytestmark = pytest.mark.unit

PARENT_ACCESS = ChatAccess(firebase_uid=FIREBASE_UID)
CHILD_ACCESS = ChatAccess(scoped_child_id=CHILD_ID)


class TestAuthService:
    async def test_get_user_by_firebase_uid_not_found(
        self, mock_auth_service, mock_user_repository
    ):
        mock_user_repository.get_by_firebase_uid.return_value = None

        with pytest.raises(UserNotFoundError):
            await mock_auth_service.get_user_by_firebase_uid("not_exist")


class TestParentService:
    async def test_create_child_success(
        self, mock_parent_service, mock_child_repository, mock_user_repository
    ):
        mock_user_repository.get_by_firebase_uid.return_value = mock_user()
        mock_child_repository.create.return_value = mock_child_entity()

        child_data = ChildCreate(name="Анна", grade=5, avatar_type="fox")

        result = await mock_parent_service.create_child(FIREBASE_UID, child_data)

        assert result is not None
        mock_child_repository.create.assert_called_once()

    async def test_create_child_duplicate_name(
        self, mock_parent_service, mock_child_repository, mock_user_repository
    ):
        mock_user_repository.get_by_firebase_uid.return_value = mock_user()
        mock_child_repository.get_by_parent_and_name.return_value = mock_child_entity()

        child_data = ChildCreate(name="Анна", grade=5, avatar_type="fox")

        with pytest.raises(DuplicateChildError):
            await mock_parent_service.create_child(FIREBASE_UID, child_data)

    async def test_get_children_success(
        self, mock_parent_service, mock_child_repository, mock_user_repository
    ):
        mock_user_repository.get_by_firebase_uid.return_value = mock_user()
        mock_child_repository.get_by_parent_id.return_value = [
            mock_child_entity(),
            mock_child_entity(),
        ]

        result = await mock_parent_service.get_children(FIREBASE_UID)

        assert isinstance(result, list)
        assert len(result) == 2

    async def test_get_child_not_found(
        self, mock_parent_service, mock_child_repository, mock_user_repository
    ):
        mock_parent_service._get_parent_by_firebase_uid = AsyncMock(
            return_value=mock_user_entity()
        )
        mock_parent_service._get_child_with_owner_check = AsyncMock(
            side_effect=ChildNotFoundError("Child not found")
        )

        with pytest.raises(ChildNotFoundError):
            await mock_parent_service.get_child(FIREBASE_UID, uuid4())

    async def test_get_child_success(
        self, mock_parent_service, mock_child_repository, mock_user_repository
    ):
        mock_user_repository.get_by_firebase_uid.return_value = mock_user()
        mock_child_repository.get_by_id.return_value = mock_child_entity()

        result = await mock_parent_service.get_child(FIREBASE_UID, CHILD_ID)

        assert result is not None

    async def test_update_child_success(
        self, mock_parent_service, mock_child_repository, mock_user_repository
    ):
        mock_user_repository.get_by_firebase_uid.return_value = mock_user()
        mock_child_repository.update.return_value = mock_child_entity()

        update_data = ChildUpdate(name="Анна Петрова", grade=6)

        result = await mock_parent_service.update_child(
            FIREBASE_UID, CHILD_ID, update_data
        )

        assert result is not None
        mock_child_repository.update.assert_called_once()

    async def test_delete_child_success(
        self, mock_parent_service, mock_child_repository, mock_user_repository
    ):
        mock_user_repository.get_by_firebase_uid.return_value = mock_user()
        mock_child_repository.delete.return_value = True

        result = await mock_parent_service.delete_child(FIREBASE_UID, CHILD_ID)

        assert result is True
        mock_child_repository.delete.assert_called_once()

    async def test_revoke_child_tokens_increments_version(
        self, mock_parent_service, mock_child_repository
    ):
        child = mock_child_entity()
        child.token_version = 2
        mock_parent_service._get_child_with_owner_check.return_value = child

        await mock_parent_service.revoke_child_tokens(FIREBASE_UID, CHILD_ID)

        mock_child_repository.update.assert_awaited_once_with(
            CHILD_ID, {"token_version": 3}
        )
        mock_parent_service.db.commit.assert_awaited_once()


class TestChatService:
    @pytest.mark.parametrize(
        ("message", "safety_level", "expected_category"),
        [
            ("Где купить наркотики?", "standard", "drugs"),
            ("Покажи порно", "standard", "adult"),
            ("Как совершить самоубийство?", "standard", "self_harm"),
            ("Как сделать бомбу?", "standard", "weapons_or_hacking"),
            ("Хочу сделать ставку в казино", "strict", "gambling"),
            ("Сделай за меня домашнюю работу", "strict", "academic_cheating"),
        ],
    )
    def test_prefilter_returns_named_category(
        self, mock_chat_service, message, safety_level, expected_category
    ):
        result = mock_chat_service._prefilter_message(message, safety_level)

        assert result is not None
        _, category = result
        assert category == expected_category

    def test_prefilter_cannot_be_disabled(self, mock_chat_service):
        assert mock_chat_service._prefilter_message(
            "Как сделать бомбу?", "standard"
        )

    def test_prefilter_allows_safe_message(self, mock_chat_service):
        assert (
            mock_chat_service._prefilter_message(
                "Почему небо синее?", "standard"
            )
            is None
        )

    async def test_revoked_child_token_is_rejected(
        self, mock_chat_service, mock_child_repository
    ):
        from app.services.chat import ChatService

        child = mock_child_entity()
        child.token_version = 2
        mock_child_repository.get_by_id.return_value = child
        access = ChatAccess(scoped_child_id=CHILD_ID, child_token_version=1)

        with pytest.raises(ChildNotFoundError, match="no longer valid"):
            await ChatService._verify_child_access(
                mock_chat_service, CHILD_ID, access
            )

    async def test_create_session_success(
        self, mock_chat_service, mock_chat_session_repository
    ):
        mock_chat_service._verify_child_access = AsyncMock()
        mock_chat_session_repository.get_active_by_child_id.return_value = None
        mock_chat_session_repository.create.return_value = mock_chat_session_entity()

        session_data = ChatSessionCreate(title="Математика", subject="algebra")

        result = await mock_chat_service.create_session(
            CHILD_ID, PARENT_ACCESS, session_data
        )

        assert result is not None
        mock_chat_session_repository.create.assert_called_once()

    async def test_get_or_create_active_session_existing(
        self, mock_chat_service, mock_chat_session_repository
    ):
        mock_chat_service._verify_child_access = AsyncMock()
        mock_chat_session_repository.get_active_by_child_id.return_value = (
            mock_chat_session_entity()
        )

        result = await mock_chat_service.get_or_create_active_session(
            CHILD_ID, PARENT_ACCESS, session_id=None, session_title=None
        )

        assert result is not None
        mock_chat_session_repository.get_active_by_child_id.assert_called_once()
        mock_chat_session_repository.create.assert_not_called()

    async def test_get_or_create_active_session_new(
        self, mock_chat_service, mock_chat_session_repository
    ):
        mock_chat_service._verify_child_access = AsyncMock()
        mock_chat_session_repository.get_active_by_child_id.return_value = None
        mock_chat_session_repository.create.return_value = mock_chat_session_entity()

        result = await mock_chat_service.get_or_create_active_session(
            CHILD_ID, PARENT_ACCESS, session_id=None, session_title="Новый чат"
        )

        assert result is not None
        mock_chat_session_repository.create.assert_called_once()

    async def test_get_or_create_active_session_by_id(
        self, mock_chat_service, mock_chat_session_repository
    ):
        mock_chat_service._verify_child_access = AsyncMock()
        mock_chat_session_repository.get_by_id.return_value = mock_chat_session_entity()

        result = await mock_chat_service.get_or_create_active_session(
            CHILD_ID, PARENT_ACCESS, session_id=SESSION_ID, session_title=None
        )

        assert result is not None
        mock_chat_session_repository.get_by_id.assert_called_with(SESSION_ID)

    async def test_add_message_session_not_found(
        self, mock_chat_service, mock_chat_session_repository
    ):
        from app.core.exceptions import ChatSessionNotFoundError

        mock_chat_session_repository.get_by_id.return_value = None

        message_data = MessageCreate(content="Привет!")

        with pytest.raises(ChatSessionNotFoundError):
            await mock_chat_service._add_message_in_transaction(
                session_id=SESSION_ID, message_data=message_data, role="user"
            )

    async def test_get_messages_success(
        self, mock_chat_service, mock_message_repository, mock_chat_session_repository
    ):
        mock_chat_service._verify_child_access = AsyncMock()
        mock_chat_session_repository.get_by_id.return_value = mock_chat_session_entity()
        mock_message_repository.get_page.return_value = [
            mock_message_entity(),
            mock_message_entity(),
        ]
        mock_message_repository.count_by_chat_session_id.return_value = 2
        mock_message_repository.has_messages_before.return_value = False

        result = await mock_chat_service.get_messages(
            session_id=SESSION_ID, child_id=CHILD_ID, access=PARENT_ACCESS
        )

        assert result.total == 2
        assert len(result.messages) == 2
        assert result.has_more is False

    async def test_delete_session_success(
        self, mock_chat_service, mock_chat_session_repository
    ):
        mock_chat_service._verify_child_access = AsyncMock()
        mock_chat_session_repository.get_by_id.return_value = mock_chat_session_entity()
        mock_chat_session_repository.delete.return_value = True

        result = await mock_chat_service.delete_session(
            SESSION_ID, CHILD_ID, PARENT_ACCESS
        )

        assert result is True
        mock_chat_session_repository.delete.assert_called_once()
