import pytest
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from app.repositories.user_repo import UserRepository
from app.repositories.child_repo import ChildRepository
from app.repositories.chat_session_repo import ChatSessionRepository
from app.repositories.message_repo import MessageRepository

pytestmark = pytest.mark.unit


class TestUserRepository:
    @pytest.fixture
    def mock_db(self):
        db = AsyncMock()
        db.execute = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        db.refresh = AsyncMock()
        db.delete = AsyncMock()
        return db

    @pytest.fixture
    def repo(self, mock_db):
        return UserRepository(mock_db)

    async def test_get_by_firebase_uid_success(self, repo, mock_db):
        mock_user = MagicMock()
        mock_user.id = uuid4()
        mock_user.firebase_uid = "test_uid"
        mock_user.email = "test@example.com"

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.first = MagicMock(return_value=mock_user)

        mock_db.execute.return_value = mock_result

        result = await repo.get_by_firebase_uid("test_uid")

        assert result is not None
        assert result.firebase_uid == "test_uid"
        mock_db.execute.assert_called_once()

    async def test_get_by_firebase_uid_not_found(self, repo, mock_db):
        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.first = MagicMock(return_value=None)

        mock_db.execute.return_value = mock_result

        result = await repo.get_by_firebase_uid("not_exist")

        assert result is None

    async def test_get_by_id_success(self, repo, mock_db):
        user_id = uuid4()
        mock_user = MagicMock()
        mock_user.id = user_id

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.first = MagicMock(return_value=mock_user)

        mock_db.execute.return_value = mock_result

        result = await repo.get_by_id(user_id)

        assert result is not None
        assert result.id == user_id

    async def test_create_user(self, repo, mock_db):
        user_data = {"firebase_uid": "new_uid", "email": "test@example.com"}

        mock_user = MagicMock()
        mock_user.id = uuid4()
        mock_user.firebase_uid = user_data["firebase_uid"]
        mock_user.email = user_data["email"]

        async def refresh_side_effect(obj):
            obj.id = mock_user.id
            obj.firebase_uid = mock_user.firebase_uid
            obj.email = mock_user.email

        mock_db.refresh.side_effect = refresh_side_effect

        result = await repo.create(user_data)

        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        assert result is not None

    async def test_update_user(self, repo, mock_db):
        user_id = uuid4()
        update_data = {"email": "updated@example.com"}

        mock_user = MagicMock()
        mock_user.id = user_id
        mock_user.email = "old@example.com"

        repo.get_by_id = AsyncMock(return_value=mock_user)

        result = await repo.update(user_id, update_data)

        assert result is not None
        assert mock_user.email == "updated@example.com"
        mock_db.flush.assert_called_once()
        mock_db.refresh.assert_called_once()

    async def test_delete_user_success(self, repo, mock_db):
        user_id = uuid4()

        mock_user = MagicMock()
        repo.get_by_id = AsyncMock(return_value=mock_user)

        result = await repo.delete(user_id)

        assert result is True
        mock_db.delete.assert_called_once_with(mock_user)
        mock_db.flush.assert_called_once()

    async def test_delete_user_not_found(self, repo, mock_db):
        user_id = uuid4()

        repo.get_by_id = AsyncMock(return_value=None)

        result = await repo.delete(user_id)

        assert result is False
        mock_db.delete.assert_not_called()


class TestChildRepository:
    @pytest.fixture
    def mock_db(self):
        db = AsyncMock()
        db.execute = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.fixture
    def repo(self, mock_db):
        return ChildRepository(mock_db)

    async def test_get_by_id_success(self, repo, mock_db):
        child_id = uuid4()
        mock_child = MagicMock()
        mock_child.id = child_id

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.first = MagicMock(return_value=mock_child)

        mock_db.execute.return_value = mock_result

        result = await repo.get_by_id(child_id)

        assert result is not None
        assert result.id == child_id

    async def test_get_by_parent_id(self, repo, mock_db):
        parent_id = uuid4()
        mock_children = [MagicMock(), MagicMock()]

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.all = MagicMock(return_value=mock_children)

        mock_db.execute.return_value = mock_result

        results = await repo.get_by_parent_id(parent_id)

        assert len(results) == 2
        mock_db.execute.assert_called_once()

    async def test_get_by_parent_and_name_found(self, repo, mock_db):
        parent_id = uuid4()
        mock_child = MagicMock()

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.first = MagicMock(return_value=mock_child)

        mock_db.execute.return_value = mock_result

        result = await repo.get_by_parent_and_name(parent_id, "Анна")

        assert result is not None

    async def test_get_by_parent_and_name_not_found(self, repo, mock_db):
        parent_id = uuid4()

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.first = MagicMock(return_value=None)

        mock_db.execute.return_value = mock_result

        result = await repo.get_by_parent_and_name(parent_id, "Nonexistent")

        assert result is None

    async def test_create_child(self, repo, mock_db):
        child_data = {
            "parent_id": uuid4(),
            "name": "Анна",
            "grade": 5,
            "avatar_type": "fox",
        }

        result = await repo.create(child_data)

        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        mock_db.refresh.assert_called_once()
        assert result is not None

    async def test_update_child(self, repo, mock_db):
        child_id = uuid4()
        update_data = {"name": "Анна Петрова", "grade": 6}

        mock_child = MagicMock()
        repo.get_by_id = AsyncMock(return_value=mock_child)

        result = await repo.update(child_id, update_data)

        assert result is not None
        assert mock_child.name == "Анна Петрова"
        assert mock_child.grade == 6
        mock_db.flush.assert_called_once()
        mock_db.refresh.assert_called_once()

    async def test_delete_child_success(self, repo, mock_db):
        child_id = uuid4()

        mock_child = MagicMock()
        repo.get_by_id = AsyncMock(return_value=mock_child)

        result = await repo.delete(child_id)

        assert result is True
        mock_db.delete.assert_called_once_with(mock_child)
        mock_db.flush.assert_called_once()

    async def test_delete_child_not_found(self, repo, mock_db):
        child_id = uuid4()

        repo.get_by_id = AsyncMock(return_value=None)

        result = await repo.delete(child_id)

        assert result is False
        mock_db.delete.assert_not_called()


class TestChatSessionRepository:
    @pytest.fixture
    def mock_db(self):
        db = AsyncMock()
        db.execute = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.fixture
    def repo(self, mock_db):
        return ChatSessionRepository(mock_db)

    async def test_get_by_id_success(self, repo, mock_db):
        """Проверяет поиск сессии по ID."""
        session_id = uuid4()
        mock_session = MagicMock()
        mock_session.id = session_id

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.first = MagicMock(return_value=mock_session)

        mock_db.execute.return_value = mock_result

        result = await repo.get_by_id(session_id)

        assert result is not None
        assert result.id == session_id

    async def test_get_by_child_id(self, repo, mock_db):
        child_id = uuid4()
        mock_sessions = [MagicMock(), MagicMock()]

        count_result = MagicMock()
        count_result.scalar_one.return_value = 2

        list_result = MagicMock()
        list_result.scalars.return_value.all.return_value = mock_sessions

        mock_db.execute.side_effect = [count_result, list_result]

        results = await repo.get_by_child_id(child_id)

        assert len(results) == 2

    async def test_get_active_by_child_id_found(self, repo, mock_db):
        child_id = uuid4()
        mock_session = MagicMock()
        mock_session.is_active = True

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.first = MagicMock(return_value=mock_session)

        mock_db.execute.return_value = mock_result

        result = await repo.get_active_by_child_id(child_id)

        assert result is not None

    async def test_get_active_by_child_id_not_found(self, repo, mock_db):
        child_id = uuid4()

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.first = MagicMock(return_value=None)

        mock_db.execute.return_value = mock_result

        result = await repo.get_active_by_child_id(child_id)

        assert result is None

    async def test_create_session(self, repo, mock_db):
        session_data = {"child_id": uuid4(), "title": "Математика", "is_active": True}

        result = await repo.create(session_data)

        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        mock_db.refresh.assert_called_once()

    async def test_update_session(self, repo, mock_db):
        session_id = uuid4()
        update_data = {"title": "Новый заголовок", "is_active": False}

        mock_session = MagicMock()
        repo.get_by_id = AsyncMock(return_value=mock_session)

        result = await repo.update(session_id, update_data)

        assert mock_session.title == "Новый заголовок"
        assert mock_session.is_active is False
        mock_db.flush.assert_called_once()

    async def test_delete_session_success(self, repo, mock_db):
        session_id = uuid4()

        mock_session = MagicMock()
        repo.get_by_id = AsyncMock(return_value=mock_session)

        result = await repo.delete(session_id)

        assert result is True
        mock_db.delete.assert_called_once_with(mock_session)


class TestMessageRepository:
    @pytest.fixture
    def mock_db(self):
        db = AsyncMock()
        db.execute = AsyncMock()
        db.add = MagicMock()
        db.flush = AsyncMock()
        db.refresh = AsyncMock()
        return db

    @pytest.fixture
    def repo(self, mock_db):
        return MessageRepository(mock_db)

    async def test_get_by_id_success(self, repo, mock_db):
        message_id = uuid4()
        mock_message = MagicMock()
        mock_message.id = message_id

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.first = MagicMock(return_value=mock_message)

        mock_db.execute.return_value = mock_result

        result = await repo.get_by_id(message_id)

        assert result is not None
        assert result.id == message_id

    async def test_get_by_chat_session_id(self, repo, mock_db):
        session_id = uuid4()
        mock_messages = [MagicMock(), MagicMock()]

        mock_result = AsyncMock()
        mock_result.scalars = MagicMock(return_value=mock_result)
        mock_result.all = MagicMock(return_value=mock_messages)

        mock_db.execute.return_value = mock_result

        results = await repo.get_by_chat_session_id(session_id)

        assert len(results) == 2

    async def test_create_message(self, repo, mock_db):
        message_data = {
            "chat_session_id": uuid4(),
            "role": "user",
            "content": "Привет!",
        }

        result = await repo.create(message_data)

        mock_db.add.assert_called_once()
        mock_db.flush.assert_called_once()
        mock_db.refresh.assert_called_once()

    async def test_update_message(self, repo, mock_db):
        message_id = uuid4()
        update_data = {"content": "Обновлённое сообщение"}

        mock_message = MagicMock()
        repo.get_by_id = AsyncMock(return_value=mock_message)

        result = await repo.update(message_id, update_data)

        assert mock_message.content == "Обновлённое сообщение"
        mock_db.flush.assert_called_once()

    async def test_delete_message_success(self, repo, mock_db):
        message_id = uuid4()

        mock_message = MagicMock()
        repo.get_by_id = AsyncMock(return_value=mock_message)

        result = await repo.delete(message_id)

        assert result is True
        mock_db.delete.assert_called_once_with(mock_message)

    async def test_delete_message_not_found(self, repo, mock_db):
        message_id = uuid4()

        repo.get_by_id = AsyncMock(return_value=None)

        result = await repo.delete(message_id)

        assert result is False
        mock_db.delete.assert_not_called()
