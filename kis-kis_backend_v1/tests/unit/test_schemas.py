import pytest
from uuid import UUID
from datetime import datetime
from pydantic import ValidationError

from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.schemas.child import ChildCreate, ChildUpdate, ChildResponse
from app.schemas.chat_session import (
    ChatSessionCreate,
    ChatSessionUpdate,
    ChatSessionResponse,
)
from app.schemas.message import MessageCreate, MessageResponse
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.auth import TokenRequest, TokenResponse


pytestmark = pytest.mark.unit


class TestUserSchemas:

    def test_user_create_valid(self):
        data = {"email": "test@example.com", "password": "secret12"}
        schema = UserCreate(**data)
        assert schema.email == "test@example.com"
        assert schema.password == "secret12"

    def test_user_create_invalid_email(self):
        data = {"email": "invalid", "password": "secret12"}
        with pytest.raises(ValidationError):
            UserCreate(**data)

    def test_user_update_partial(self):
        schema = UserUpdate(email="new@example.com")
        assert schema.email == "new@example.com"

    def test_user_update_empty(self):
        schema = UserUpdate()
        assert schema.email is None

    def test_user_response_valid(self, user_data):
        schema = UserResponse(**user_data)
        assert isinstance(schema.id, UUID)
        assert isinstance(schema.created_at, datetime)


class TestChildSchemas:

    def test_child_create_valid(self):
        data = {
            "name": "Анна",
            "grade": 5,
            "avatar_type": "fox",
            "legal_rep_consent": True,
        }
        schema = ChildCreate(**data)
        assert schema.name == "Анна"
        assert schema.grade == 5

    def test_child_create_empty_name(self):
        with pytest.raises(ValidationError):
            ChildCreate(name="")

    def test_child_create_whitespace_name(self):
        with pytest.raises(ValidationError):
            ChildCreate(name="   ")

    def test_child_create_grade_boundaries(self):
        with pytest.raises(ValidationError):
            ChildCreate(name="Анна", grade=0)
        with pytest.raises(ValidationError):
            ChildCreate(name="Анна", grade=12)

    def test_child_create_invalid_avatar(self):
        with pytest.raises(ValidationError):
            ChildCreate(name="Анна", avatar_type="dragon")

    def test_child_create_does_not_require_consent_in_body(self):
        schema = ChildCreate(name="Анна", grade=5)
        assert schema.legal_rep_consent is None
        assert schema.journal_consent is None

    def test_child_update_valid(self):
        schema = ChildUpdate(name="Анна Петрова", grade=6)
        assert schema.name == "Анна Петрова"
        assert schema.grade == 6

    def test_child_response_valid(self, child_data):
        schema = ChildResponse(**child_data)
        assert isinstance(schema.id, UUID)
        assert isinstance(schema.parent_id, UUID)


class TestChatSessionSchemas:

    def test_chat_session_create_valid(self):
        data = {"title": "Математика", "subject": "algebra"}
        schema = ChatSessionCreate(**data)
        assert schema.title == "Математика"
        assert schema.subject == "algebra"

    def test_chat_session_create_default_title(self):
        schema = ChatSessionCreate()
        assert schema.title == "New Chat"
        assert schema.is_active is True

    def test_chat_session_create_empty_title_becomes_default(self):
        schema = ChatSessionCreate(title="")
        assert schema.title == "New Chat"

    def test_chat_session_update_valid(self):
        schema = ChatSessionUpdate(title="Новый заголовок", is_active=False)
        assert schema.title == "Новый заголовок"
        assert schema.is_active is False

    def test_chat_session_response_valid(self, chat_session_data):
        schema = ChatSessionResponse(**chat_session_data)
        assert isinstance(schema.id, UUID)
        assert isinstance(schema.child_id, UUID)


class TestMessageSchemas:

    def test_message_create_valid(self):
        schema = MessageCreate(content="Привет!")
        assert schema.content == "Привет!"

    def test_message_create_empty_content(self):
        with pytest.raises(ValidationError):
            MessageCreate(content="")

    def test_message_response_valid(self, message_data):
        schema = MessageResponse(**message_data)
        assert schema.role in ["user", "assistant"]

    def test_message_response_invalid_role(self, message_data):
        message_data["role"] = "invalid"
        with pytest.raises(ValidationError):
            MessageResponse(**message_data)


class TestChatSchemas:

    def test_chat_request_valid(self, chat_request_data):
        schema = ChatRequest(**chat_request_data)
        assert isinstance(schema.child_id, UUID)
        assert schema.message == "Как решить уравнение?"

    def test_chat_request_empty_message(self, chat_request_data):
        chat_request_data["message"] = ""
        with pytest.raises(ValidationError):
            ChatRequest(**chat_request_data)

    def test_chat_response_valid(self):
        data = {
            "reply": "Ответ",
            "model_used": "gigachat",
            "session_id": "123e4567-e89b-12d3-a456-426614174000",
        }
        schema = ChatResponse(**data)
        assert schema.reply == "Ответ"


class TestAuthSchemas:

    def test_token_request_valid(self):
        schema = TokenRequest(token="eyJhbGciOiJSUzI1NiJ9")
        assert schema.token == "eyJhbGciOiJSUzI1NiJ9"



    def test_token_response_valid(self):
        schema = TokenResponse(valid=True, uid="firebase123")
        assert schema.valid is True
        assert schema.uid == "firebase123"
