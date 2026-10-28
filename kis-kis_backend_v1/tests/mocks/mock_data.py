from datetime import datetime
from uuid import uuid4, UUID
from typing import Optional, Dict, Any
from unittest.mock import MagicMock

USER_ID = uuid4()
CHILD_ID = uuid4()
SESSION_ID = uuid4()
MESSAGE_ID = uuid4()
PASSWORD_HASH = "hashed-password"


def mock_user_entity(user_id: UUID = USER_ID):
    user = MagicMock()
    user.id = user_id
    user.email = "parent@example.com"
    user.password_hash = PASSWORD_HASH
    user.parent_consent = True
    user.parent_consent_at = datetime(2024, 1, 1, 12, 0, 0)
    user.legal_rep_consent = True
    user.legal_rep_consent_at = datetime(2024, 1, 1, 12, 0, 0)
    user.journal_consent = False
    user.journal_consent_at = None
    user.processing_restricted = False
    user.created_at = datetime(2024, 1, 1, 12, 0, 0)
    user.consents = []
    return user


def mock_child_entity(child_id: UUID = CHILD_ID, parent_id: UUID = USER_ID):
    child = MagicMock()
    child.id = child_id
    child.parent_id = parent_id
    child.name = "Анна"
    child.grade = 5
    child.avatar_type = "fox"
    child.teaching_profile = "mentor"
    child.safety_level = "standard"
    child.custom_instructions = None
    child.legal_rep_consent = True
    child.legal_rep_consent_at = datetime(2024, 1, 1, 12, 0, 0)
    child.journal_consent = False
    child.journal_consent_at = None
    child.token_version = 0
    child.stars_earned = 0
    child.created_at = datetime(2024, 1, 1, 12, 0, 0)
    return child


def mock_chat_session_entity(session_id: UUID = SESSION_ID, child_id: UUID = CHILD_ID):
    session = MagicMock()
    session.id = session_id
    session.child_id = child_id
    session.title = "Новый чат"
    session.subject = None
    session.is_active = True
    session.parent_summary = None
    session.safety_notes = None
    session.kind = "chat"
    session.created_at = datetime(2024, 1, 1, 12, 0, 0)
    session.updated_at = datetime(2024, 1, 1, 12, 0, 0)
    return session


def mock_message_entity(message_id: UUID = MESSAGE_ID, session_id: UUID = SESSION_ID):
    message = MagicMock()
    message.id = message_id
    message.chat_session_id = session_id
    message.role = "user"
    message.content = "Тестовое сообщение"
    message.model_used = "gigachat"
    message.tokens_used = 150
    message.created_at = datetime(2024, 1, 1, 12, 0, 0)
    return message


def mock_user_list(count: int = 2):
    return [mock_user_entity() for _ in range(count)]


def mock_child_list(parent_id: UUID = USER_ID, count: int = 2):
    return [mock_child_entity(parent_id=parent_id) for _ in range(count)]


def mock_session_list(child_id: UUID = CHILD_ID, count: int = 2):
    return [mock_chat_session_entity(child_id=child_id) for _ in range(count)]


def mock_message_list(session_id: UUID = SESSION_ID, count: int = 2):
    return [mock_message_entity(session_id=session_id) for _ in range(count)]


def mock_user(
    user_id: UUID = USER_ID,
    email: str = "parent@example.com",
    created_at: datetime = datetime(2024, 1, 1, 12, 0, 0),
) -> Dict[str, Any]:
    return {
        "id": user_id,
        "email": email,
        "created_at": created_at,
    }


def mock_child(
    child_id: UUID = CHILD_ID,
    parent_id: UUID = USER_ID,
    name: str = "Анна",
    grade: Optional[int] = 5,
    avatar_type: str = "fox",
    created_at: datetime = datetime(2024, 1, 1, 12, 0, 0),
) -> Dict[str, Any]:
    return {
        "id": child_id,
        "parent_id": parent_id,
        "name": name,
        "grade": grade,
        "avatar_type": avatar_type,
        "legal_rep_consent": True,
        "journal_consent": False,
        "created_at": created_at,
    }


def mock_chat_session(
    session_id: UUID = SESSION_ID,
    child_id: UUID = CHILD_ID,
    title: str = "Новый чат",
    subject: Optional[str] = None,
    is_active: bool = True,
    created_at: datetime = datetime(2024, 1, 1, 12, 0, 0),
    updated_at: datetime = datetime(2024, 1, 1, 12, 0, 0),
) -> Dict[str, Any]:
    return {
        "id": session_id,
        "child_id": child_id,
        "title": title,
        "subject": subject,
        "is_active": is_active,
        "created_at": created_at,
        "updated_at": updated_at,
    }


def mock_message(
    message_id: UUID = MESSAGE_ID,
    session_id: UUID = SESSION_ID,
    role: str = "user",
    content: str = "Тестовое сообщение",
    model_used: str = "gigachat",
    tokens_used: Optional[int] = 150,
    created_at: datetime = datetime(2024, 1, 1, 12, 0, 0),
) -> Dict[str, Any]:
    return {
        "id": message_id,
        "chat_session_id": session_id,
        "role": role,
        "content": content,
        "model_used": model_used,
        "tokens_used": tokens_used,
        "created_at": created_at,
    }


def mock_chat_request(
    child_id: UUID = CHILD_ID,
    message: str = "Как решить уравнение?",
    session_id: Optional[UUID] = None,
    session_title: Optional[str] = None,
) -> Dict[str, Any]:
    return {
        "child_id": str(child_id),
        "message": message,
        "session_id": str(session_id) if session_id else None,
        "session_title": session_title,
    }


def mock_llm_response(
    content: str = "Вот решение уравнения...", tokens_used: int = 150
) -> tuple:
    return (content, tokens_used)
