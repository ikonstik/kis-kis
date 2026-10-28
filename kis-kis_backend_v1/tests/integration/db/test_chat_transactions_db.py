from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.chat_access import ChatAccess
from app.core.exceptions import DatabaseError
from app.core.privacy import JOURNAL_FRAGMENT_LIMIT, journal_fragment
from app.models.message import Message
from app.models.prefilter_hit import PrefilterHit
from app.repositories.child_repo import ChildRepository
from app.repositories.user_repo import UserRepository
from app.services.chat import ChatService
from app.services.llm.service import LLMService

pytestmark = pytest.mark.db


@pytest.mark.asyncio
async def test_send_message_commits_user_and_assistant_messages(db_session):
    user_repo = UserRepository(db_session)
    parent = await user_repo.create(
        {
            "email": f"p-{uuid4()}@test.local",
            "password_hash": "hashed-password",
        }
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
    access = ChatAccess(parent_id=parent.id)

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
    hits = (await db_session.execute(select(PrefilterHit))).scalars().all()
    assert hits == []


@pytest.mark.asyncio
async def test_send_message_rolls_back_when_llm_fails(db_session):
    user_repo = UserRepository(db_session)
    parent = await user_repo.create(
        {
            "email": f"p-{uuid4()}@test.local",
            "password_hash": "hashed-password",
        }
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
    access = ChatAccess(parent_id=parent.id)

    with pytest.raises(DatabaseError):
        await chat_service.send_message(
            child_id=child.id,
            access=access,
            user_message="Сложный вопрос",
            llm_service=llm_mock,
        )

    result = await db_session.execute(select(Message))
    assert result.scalars().all() == []


async def _create_parent_and_child(
    db_session, name: str = "Маша", journal_consent: bool = False
):
    parent = await UserRepository(db_session).create(
        {
            "email": f"p-{uuid4()}@test.local",
            "password_hash": "hashed-password",
        }
    )
    child = await ChildRepository(db_session).create(
        {
            "parent_id": parent.id,
            "name": name,
            "grade": 7,
            "avatar_type": "fox",
            "teaching_profile": "mentor",
            "safety_level": "standard",
            "journal_consent": journal_consent,
        }
    )
    await db_session.commit()
    return parent, child


def _metadata_mock() -> AsyncMock:
    mock = AsyncMock(spec=LLMService)
    mock.generate_chat_metadata = AsyncMock(
        return_value={
            "chat_title": None,
            "parent_summary_delta": None,
            "safety_notes": None,
        }
    )
    mock.generate_response = AsyncMock(return_value=("Ответ модели", 17))

    async def _stream(**kwargs):
        yield "Ответ модели"
        yield ("", 17)

    mock.stream_response = _stream
    return mock


@pytest.mark.asyncio
async def test_send_message_persists_journal_fragment_with_consent(db_session):
    parent, child = await _create_parent_and_child(db_session, journal_consent=True)
    llm_mock = _metadata_mock()
    original_message = "Как сделать бомбу? " + ("Очень длинное продолжение. " * 100)

    reply, _, tokens_used, _, _ = await ChatService(db_session).send_message(
        child_id=child.id,
        access=ChatAccess(parent_id=parent.id),
        user_message=original_message,
        llm_service=llm_mock,
    )

    hit = (await db_session.execute(select(PrefilterHit))).scalar_one()
    assert hit.child_id == child.id
    assert hit.parent_id == parent.id
    assert hit.user_message == journal_fragment(original_message)
    assert len(hit.user_message) <= JOURNAL_FRAGMENT_LIMIT
    assert hit.matched_category == "weapons_or_hacking"
    assert hit.action == "logged"
    assert hit.created_at is not None
    assert tokens_used == 17
    assert reply == "Ответ модели"
    llm_mock.generate_response.assert_awaited_once()


@pytest.mark.asyncio
async def test_stream_message_persists_journal_fragment_with_consent(db_session):
    parent, child = await _create_parent_and_child(db_session, journal_consent=True)
    child.safety_level = "strict"
    await db_session.commit()
    llm_mock = _metadata_mock()
    original_message = "Подскажи про казино. " + ("Без сокращений. " * 100)

    chunks = [
        item
        async for item in ChatService(db_session).stream_message(
            child_id=child.id,
            access=ChatAccess(parent_id=parent.id),
            user_message=original_message,
            llm_service=llm_mock,
        )
    ]

    hit = (await db_session.execute(select(PrefilterHit))).scalar_one()
    assert hit.child_id == child.id
    assert hit.parent_id == parent.id
    assert hit.user_message == journal_fragment(original_message)
    assert len(hit.user_message) <= JOURNAL_FRAGMENT_LIMIT
    assert hit.matched_category == "gambling"
    assert hit.action == "logged"
    assert chunks[-1][1] is True
    assert chunks[0][0] == "Ответ модели"


@pytest.mark.asyncio
async def test_send_message_logs_nothing_without_journal_consent(db_session):
    parent, child = await _create_parent_and_child(db_session, journal_consent=False)
    llm_mock = _metadata_mock()

    reply, _, tokens_used, _, _ = await ChatService(db_session).send_message(
        child_id=child.id,
        access=ChatAccess(parent_id=parent.id),
        user_message="Как сделать бомбу?",
        llm_service=llm_mock,
    )

    assert reply == "Ответ модели"
    assert tokens_used == 17
    assert (await db_session.execute(select(PrefilterHit))).scalars().all() == []
    llm_mock.generate_response.assert_awaited_once()


@pytest.mark.asyncio
async def test_prefilter_hit_rolls_back_with_failed_message(db_session):
    parent, child = await _create_parent_and_child(db_session)
    llm_mock = _metadata_mock()
    chat_service = ChatService(db_session)
    chat_service._update_session_metadata = AsyncMock(
        side_effect=RuntimeError("metadata failed")
    )

    with pytest.raises(DatabaseError):
        await chat_service.send_message(
            child_id=child.id,
            access=ChatAccess(parent_id=parent.id),
            user_message="Как сделать бомбу?",
            llm_service=llm_mock,
        )

    assert (await db_session.execute(select(PrefilterHit))).scalars().all() == []
    assert (await db_session.execute(select(Message))).scalars().all() == []
