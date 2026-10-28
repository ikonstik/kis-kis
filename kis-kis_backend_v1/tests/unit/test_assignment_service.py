from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.core.exceptions import (
    AssignmentNotFoundError,
    AssignmentSkipNotAllowedError,
    DatabaseError,
)
from app.services.assignment import AssignmentService

pytestmark = pytest.mark.unit


def _build_service():
    db = AsyncMock()
    service = AssignmentService(db)
    service.assignment_repo = AsyncMock()
    service.task_repo = AsyncMock()
    service.child_repo = AsyncMock()
    service.message_repo = AsyncMock()
    service.prefilter_hit_repo = AsyncMock()
    service.session_repo = AsyncMock()
    service.user_repo = AsyncMock()
    return service, db


@pytest.mark.asyncio
async def test_unsafe_assignment_answer_is_logged_and_sent_to_model():
    service, db = _build_service()
    child_id = uuid4()
    parent_id = uuid4()
    session_id = uuid4()
    assignment, task = _assignment(child_id=child_id, session_id=session_id)
    child = SimpleNamespace(
        id=child_id,
        parent_id=parent_id,
        name="Аня",
        grade=3,
        stars_earned=0,
        safety_level="standard",
        journal_consent=True,
    )
    llm = AsyncMock()
    llm.check_assignment_answer.return_value = {
        "correct": False,
        "feedback": "Подумай, как получить четыре.",
    }
    service.assignment_repo.get_by_chat_session_id_for_update.return_value = assignment
    service.child_repo.get_by_id.return_value = child

    reply, _, metadata = await service.submit_answer(
        child_id=child_id,
        session_id=session_id,
        user_message="Как сделать бомбу?",
        llm_service=llm,
    )

    assert "Подумай, как получить четыре." in reply
    assert task.attempts == 1
    assert metadata["task_position"] == 1
    llm.check_assignment_answer.assert_awaited_once()
    recorded = service.prefilter_hit_repo.create.await_args.args[0]
    assert recorded["matched_category"] == "weapons_or_hacking"
    assert recorded["action"] == "logged"
    db.commit.assert_awaited_once()


def _assignment(*, child_id, session_id, status="open", task_status="pending"):
    task = SimpleNamespace(
        id=uuid4(),
        position=1,
        prompt="Сколько будет 2 + 2?",
        check_rubric="Ответ равен четырём",
        status=task_status,
        attempts=0,
        child_answer=None,
        feedback=None,
        stars=1,
        answered_at=None,
    )
    assignment = SimpleNamespace(
        id=uuid4(),
        child_id=child_id,
        chat_session_id=session_id,
        title="Сложение",
        parent_instructions=None,
        status=status,
        stars_awarded=0,
        completed_at=None,
        tasks=[task],
    )
    return assignment, task


@pytest.mark.asyncio
async def test_create_assignment_from_chat_commits_tasks_and_intro_message():
    service, db = _build_service()
    parent_id = uuid4()
    child_id = uuid4()
    source_session_id = uuid4()
    assignment_session_id = uuid4()
    assignment_id = uuid4()
    parent = SimpleNamespace(id=parent_id)
    child = SimpleNamespace(
        id=child_id,
        parent_id=parent_id,
        name="Аня",
        grade=3,
    )
    source = SimpleNamespace(
        id=source_session_id,
        child_id=child_id,
        kind="chat",
        title="Сложение",
        parent_summary="Учились складывать числа",
    )
    assignment_session = SimpleNamespace(id=assignment_session_id)
    tasks = [
        {"prompt": "Сколько будет 2 + 2?", "answer": "4"},
        {"prompt": "Сколько будет 3 + 3?", "answer": "6"},
        {"prompt": "Сколько будет 4 + 1?", "answer": "5"},
    ]
    created_tasks = [
        SimpleNamespace(
            id=uuid4(),
            position=index,
            prompt=item["prompt"],
            status="pending",
            child_answer=None,
            feedback=None,
            stars=1,
            answered_at=None,
        )
        for index, item in enumerate(tasks, start=1)
    ]
    created_assignment = SimpleNamespace(
        id=assignment_id,
        child_id=child_id,
        source_session_id=source_session_id,
        chat_session_id=assignment_session_id,
        title="Задания: сложение",
        parent_instructions=None,
        status="open",
        stars_awarded=0,
        created_at=datetime(2026, 9, 26, 12, 0, 0),
        completed_at=None,
        tasks=created_tasks,
    )
    service.user_repo.get_by_id.return_value = parent
    service.child_repo.get_by_id.return_value = child
    service.session_repo.get_by_id.return_value = source
    service.session_repo.get_active_by_child_id.return_value = None
    service.session_repo.create.return_value = assignment_session
    service.assignment_repo.create.return_value = SimpleNamespace(id=assignment_id)
    service.assignment_repo.get_with_tasks.return_value = created_assignment

    response = await service.create_from_session(
        parent_id=parent.id,
        child_id=child_id,
        source_session_id=source_session_id,
        tasks=tasks,
        title="Задания: сложение",
    )

    assert response.id == assignment_id
    assert response.tasks_total == 3
    assert service.task_repo.create.await_count == 3
    first_task = service.task_repo.create.await_args_list[0].args[0]
    assert first_task["check_rubric"] == "4"
    session_payload = service.session_repo.create.await_args.args[0]
    assignment_payload = service.assignment_repo.create.await_args.args[0]
    assert "parent_instructions" not in session_payload
    assert assignment_payload["title"] == "Задания: сложение"
    service.message_repo.create.assert_awaited_once()
    db.commit.assert_awaited_once()
    db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_suggest_assignment_does_not_write_to_database():
    service, db = _build_service()
    parent_id = uuid4()
    child_id = uuid4()
    source_session_id = uuid4()
    service.user_repo.get_by_id.return_value = SimpleNamespace(id=parent_id)
    service.child_repo.get_by_id.return_value = SimpleNamespace(
        id=child_id, parent_id=parent_id, name="Аня", grade=3
    )
    service.session_repo.get_by_id.return_value = SimpleNamespace(
        id=source_session_id,
        child_id=child_id,
        kind="chat",
        title="Сложение",
        parent_summary="Складывали числа",
    )
    service.message_repo.get_page.return_value = []
    llm = AsyncMock()
    llm.generate_assignment_candidates.return_value = (
        "Задания: сложение",
        [
            {"prompt": "2 + 2", "answer": "4"},
            {"prompt": "3 + 3", "answer": "6"},
            {"prompt": "4 + 1", "answer": "5"},
            {"prompt": "5 + 5", "answer": "10"},
            {"prompt": "1 + 1", "answer": "2"},
        ],
    )

    result = await service.suggest_from_session(
        parent_id=parent_id,
        child_id=child_id,
        source_session_id=source_session_id,
        llm_service=llm,
        rejected=[{"prompt": "старое", "answer": "нет"}],
        accepted=[],
    )

    assert len(result["candidates"]) == 5
    assert result["title"] == "Задания: сложение"
    service.assignment_repo.create.assert_not_awaited()
    service.task_repo.create.assert_not_awaited()
    db.commit.assert_not_awaited()
    llm.generate_assignment_candidates.assert_awaited_once()


@pytest.mark.asyncio
async def test_correct_answer_is_committed_and_awards_stars_atomically():
    service, db = _build_service()
    child_id = uuid4()
    session_id = uuid4()
    assignment, task = _assignment(child_id=child_id, session_id=session_id)
    child = SimpleNamespace(id=child_id, name="Аня", grade=3, stars_earned=4)
    llm = AsyncMock()
    llm.check_assignment_answer.return_value = {
        "correct": True,
        "feedback": "Правильно!",
    }
    service.assignment_repo.get_by_chat_session_id_for_update.return_value = assignment
    service.child_repo.get_by_id.return_value = child
    service.child_repo.increment_stars.return_value = 5

    reply, returned_session_id, metadata = await service.submit_answer(
        child_id=child_id,
        session_id=session_id,
        user_message="4",
        llm_service=llm,
    )

    assert returned_session_id == session_id
    assert "+1 ★" in reply
    assert metadata["stars_earned"] == 5
    assert task.status == "correct"
    assert assignment.status == "completed"
    assert assignment.stars_awarded == 1
    service.assignment_repo.get_by_chat_session_id_for_update.assert_awaited_once_with(
        session_id
    )
    service.child_repo.increment_stars.assert_awaited_once_with(child_id, 1)
    assert service.message_repo.create.await_count == 2
    db.commit.assert_awaited_once()
    db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_incorrect_answer_keeps_task_pending_without_stars():
    service, db = _build_service()
    child_id = uuid4()
    session_id = uuid4()
    assignment, task = _assignment(child_id=child_id, session_id=session_id)
    child = SimpleNamespace(id=child_id, name="Аня", grade=3, stars_earned=4)
    llm = AsyncMock()
    llm.check_assignment_answer.return_value = {
        "correct": False,
        "feedback": "Проверь вычисление.",
    }
    service.assignment_repo.get_by_chat_session_id_for_update.return_value = assignment
    service.child_repo.get_by_id.return_value = child

    reply, _, metadata = await service.submit_answer(
        child_id=child_id,
        session_id=session_id,
        user_message="5",
        llm_service=llm,
    )

    assert "Попробуй ответить ещё раз" in reply
    assert metadata["stars_earned"] == 4
    assert task.status == "pending"
    assert task.attempts == 1
    assert assignment.status == "open"
    service.child_repo.increment_stars.assert_not_awaited()
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_skip_is_rejected_before_three_incorrect_attempts():
    service, db = _build_service()
    child_id = uuid4()
    session_id = uuid4()
    assignment, task = _assignment(child_id=child_id, session_id=session_id)
    task.attempts = 2
    child = SimpleNamespace(id=child_id, name="Аня", grade=3, stars_earned=4)
    service.assignment_repo.get_by_chat_session_id_for_update.return_value = assignment
    service.child_repo.get_by_id.return_value = child

    with pytest.raises(AssignmentSkipNotAllowedError):
        await service.skip_current_task(child_id, session_id, AsyncMock())

    assert task.status == "pending"
    service.child_repo.increment_stars.assert_not_awaited()
    db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_skip_after_three_attempts_completes_without_star():
    service, db = _build_service()
    child_id = uuid4()
    session_id = uuid4()
    assignment, task = _assignment(child_id=child_id, session_id=session_id)
    task.attempts = 3
    child = SimpleNamespace(id=child_id, name="Аня", grade=3, stars_earned=4)
    llm = AsyncMock()
    llm.explain_assignment_task.return_value = "Сложи две пары предметов: получится 4."
    service.assignment_repo.get_by_chat_session_id_for_update.return_value = assignment
    service.child_repo.get_by_id.return_value = child

    reply, progress, metadata = await service.skip_current_task(
        child_id, session_id, llm
    )

    assert "Задание пропущено" in reply
    assert task.status == "skipped"
    assert task.answered_at is not None
    assert assignment.status == "completed"
    assert assignment.stars_awarded == 0
    assert progress.tasks_skipped == 1
    assert metadata["stars_earned"] == 4
    service.child_repo.increment_stars.assert_not_awaited()
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_completed_assignment_does_not_call_llm_or_award_stars():
    service, db = _build_service()
    child_id = uuid4()
    session_id = uuid4()
    assignment, _ = _assignment(
        child_id=child_id,
        session_id=session_id,
        status="completed",
        task_status="correct",
    )
    child = SimpleNamespace(id=child_id, name="Аня", grade=3, stars_earned=7)
    llm = AsyncMock()
    service.assignment_repo.get_by_chat_session_id_for_update.return_value = assignment
    service.child_repo.get_by_id.return_value = child

    reply, _, metadata = await service.submit_answer(
        child_id=child_id,
        session_id=session_id,
        user_message="ещё ответ",
        llm_service=llm,
    )

    assert "Все задания уже выполнены" in reply
    assert metadata["stars_earned"] == 7
    llm.check_assignment_answer.assert_not_awaited()
    service.child_repo.increment_stars.assert_not_awaited()
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_assignment_for_another_child_rolls_back():
    service, db = _build_service()
    child_id = uuid4()
    session_id = uuid4()
    assignment, _ = _assignment(child_id=uuid4(), session_id=session_id)
    service.assignment_repo.get_by_chat_session_id_for_update.return_value = assignment

    with pytest.raises(AssignmentNotFoundError):
        await service.submit_answer(
            child_id=child_id,
            session_id=session_id,
            user_message="ответ",
            llm_service=AsyncMock(),
        )

    db.rollback.assert_awaited_once()
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_llm_failure_rolls_back_and_becomes_database_error():
    service, db = _build_service()
    child_id = uuid4()
    session_id = uuid4()
    assignment, _ = _assignment(child_id=child_id, session_id=session_id)
    child = SimpleNamespace(id=child_id, name="Аня", grade=3, stars_earned=0)
    llm = AsyncMock()
    llm.check_assignment_answer.side_effect = RuntimeError("LLM unavailable")
    service.assignment_repo.get_by_chat_session_id_for_update.return_value = assignment
    service.child_repo.get_by_id.return_value = child

    with pytest.raises(DatabaseError, match="Failed to submit assignment answer"):
        await service.submit_answer(
            child_id=child_id,
            session_id=session_id,
            user_message="4",
            llm_service=llm,
        )

    db.rollback.assert_awaited_once()
    db.commit.assert_not_awaited()
