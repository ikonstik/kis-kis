from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.chat_access import ChatAccess
from app.core.exceptions import DatabaseError
from app.models.message import Message
from app.repositories.child_repo import ChildRepository
from app.repositories.user_repo import UserRepository
from app.services.chat import ChatService
from app.services.llm.service import LLMService

pytestmark = pytest.mark.db


@pytest.mark.asyncio
async def test_send_message_commits_user_and_assistant_messages(db_session):
    user_repo = UserRepository(db_session)
    parent = await user_repo.create(
        {"firebase_uid": f"parent_{uuid4()}", "email": f"p-{uuid4()}@test.local"}
    )
    child_repo = ChildRepository(db_session)
    child = await child_repo.create(
        {
            "parent_id": parent.id,
            "name": "Оля",
            "grade": 5,
            "avatar_type": "fox",
        }
    )
    await db_session.commit()

    llm_mock = AsyncMock(spec=LLMService)
    llm_mock.generate_response = AsyncMock(return_value=("Ответ ИИ", 42))
    llm_mock.generate_chat_metadata = AsyncMock(
        return_value={
            "chat_title": None,
            "parent_summary_delta": None,
            "safety_notes": None,
        }
    )

    chat_service = ChatService(db_session)
    access = ChatAccess(firebase_uid=parent.firebase_uid)

    reply, session_id, tokens_used, _, _ = await chat_service.send_message(
        child_id=child.id,
        access=access,
        user_message="2+2?",
        llm_service=llm_mock,
    )

    assert reply == "Ответ ИИ"
    assert tokens_used == 42

    result = await db_session.execute(
        select(Message).where(Message.chat_session_id == session_id)
    )
    messages = result.scalars().all()
    assert len(messages) == 2
    assert messages[0].role == "user"
    assert messages[1].role == "assistant"


@pytest.mark.asyncio
async def test_send_message_rolls_back_when_llm_fails(db_session):
    user_repo = UserRepository(db_session)
    parent = await user_repo.create(
        {"firebase_uid": f"parent_{uuid4()}", "email": f"p-{uuid4()}@test.local"}
    )
    child_repo = ChildRepository(db_session)
    child = await child_repo.create(
        {
            "parent_id": parent.id,
            "name": "Игорь",
            "grade": 6,
            "avatar_type": "bear",
        }
    )
    await db_session.commit()

    llm_mock = AsyncMock(spec=LLMService)
    llm_mock.generate_response = AsyncMock(side_effect=RuntimeError("LLM down"))

    chat_service = ChatService(db_session)
    access = ChatAccess(firebase_uid=parent.firebase_uid)

    with pytest.raises(DatabaseError):
        await chat_service.send_message(
            child_id=child.id,
            access=access,
            user_message="Сложный вопрос",
            llm_service=llm_mock,
        )

    result = await db_session.execute(select(Message))
    assert result.scalars().all() == []
