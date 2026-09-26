import asyncio
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DatabaseError
from app.models.assignment import Assignment, AssignmentTask
from app.models.chat_session import ChatSession
from app.models.child import Child
from app.models.message import Message
from app.models.user import User
from app.services.assignment import AssignmentService

pytestmark = pytest.mark.db


async def _create_assignment(db_session):
    parent = User(
        firebase_uid=f"parent_{uuid4()}",
        email=f"p-{uuid4()}@test.local",
    )
    child = Child(
        parent=parent,
        name="Аня",
        grade=3,
        avatar_type="fox",
    )
    chat_session = ChatSession(
        child=child,
        title="Задания по сложению",
        kind="assignment",
        is_active=True,
    )
    assignment = Assignment(
        child=child,
        chat_session=chat_session,
        title="Сложение",
        status="open",
        stars_awarded=0,
    )
    assignment.tasks.append(
        AssignmentTask(
            position=1,
            prompt="Сколько будет 2 + 2?",
            check_rubric="Ответ равен четырём",
            status="pending",
            stars=1,
        )
    )
    db_session.add(parent)
    await db_session.commit()
    return child.id, chat_session.id, assignment.id


@pytest.mark.asyncio
async def test_submit_answer_commits_task_and_stars_atomically(db_session):
    child_id, session_id, assignment_id = await _create_assignment(db_session)
    llm = AsyncMock()
    llm.check_assignment_answer.return_value = {
        "correct": True,
        "feedback": "Правильно!",
    }

    service = AssignmentService(db_session)
    _, _, metadata = await service.submit_answer(
        child_id=child_id,
        session_id=session_id,
        user_message="4",
        llm_service=llm,
    )

    child = await db_session.get(Child, child_id)
    await db_session.refresh(child)
    assignment_status, stars_awarded = (
        await db_session.execute(
            select(Assignment.status, Assignment.stars_awarded).where(
                Assignment.id == assignment_id
            )
        )
    ).one()
    task = (
        await db_session.execute(
            select(AssignmentTask).where(
                AssignmentTask.assignment_id == assignment_id
            )
        )
    ).scalar_one()

    assert task.status == "correct"
    assert assignment_status == "completed"
    assert stars_awarded == 1
    assert child.stars_earned == 1
    assert metadata["stars_earned"] == 1


@pytest.mark.asyncio
async def test_submit_answer_rolls_back_messages_and_progress(db_session):
    child_id, session_id, assignment_id = await _create_assignment(db_session)
    llm = AsyncMock()
    llm.check_assignment_answer.side_effect = RuntimeError("LLM down")
    service = AssignmentService(db_session)

    with pytest.raises(DatabaseError):
        await service.submit_answer(
            child_id=child_id,
            session_id=session_id,
            user_message="4",
            llm_service=llm,
        )

    assignment = await db_session.get(Assignment, assignment_id)
    child = await db_session.get(Child, child_id)
    task = (
        await db_session.execute(
            select(AssignmentTask).where(
                AssignmentTask.assignment_id == assignment_id
            )
        )
    ).scalar_one()
    messages = (
        await db_session.execute(
            select(Message).where(Message.chat_session_id == session_id)
        )
    ).scalars().all()

    assert task.status == "pending"
    assert assignment.status == "open"
    assert assignment.stars_awarded == 0
    assert child.stars_earned == 0
    assert messages == []


@pytest.mark.asyncio
async def test_skip_after_three_attempts_completes_without_star(db_session):
    child_id, session_id, assignment_id = await _create_assignment(db_session)
    task = (
        await db_session.execute(
            select(AssignmentTask).where(
                AssignmentTask.assignment_id == assignment_id
            )
        )
    ).scalar_one()
    task.attempts = 3
    await db_session.commit()
    llm = AsyncMock()
    llm.explain_assignment_task.return_value = "Сложи 2 и 2: получится 4."

    _, progress, metadata = await AssignmentService(db_session).skip_current_task(
        child_id, session_id, llm
    )

    await db_session.refresh(task)
    assignment = await db_session.get(Assignment, assignment_id)
    child = await db_session.get(Child, child_id)
    assert task.status == "skipped"
    assert task.answered_at is not None
    assert assignment.status == "completed"
    assert assignment.stars_awarded == 0
    assert child.stars_earned == 0
    assert progress.tasks_skipped == 1
    assert metadata["stars_earned"] == 0


@pytest.mark.asyncio
async def test_concurrent_answers_award_single_task_once(db_engine, db_session):
    child_id, session_id, assignment_id = await _create_assignment(db_session)

    class CorrectLLM:
        async def check_assignment_answer(self, **_kwargs):
            await asyncio.sleep(0.05)
            return {"correct": True, "feedback": "Правильно!"}

    async def submit():
        async with AsyncSession(db_engine, expire_on_commit=False) as session:
            return await AssignmentService(session).submit_answer(
                child_id=child_id,
                session_id=session_id,
                user_message="4",
                llm_service=CorrectLLM(),
            )

    await asyncio.gather(submit(), submit())
    db_session.expire_all()

    assignment = await db_session.get(Assignment, assignment_id)
    child = await db_session.get(Child, child_id)
    task = (
        await db_session.execute(
            select(AssignmentTask).where(
                AssignmentTask.assignment_id == assignment_id
            )
        )
    ).scalar_one()

    assert task.status == "correct"
    assert assignment.stars_awarded == 1
    assert child.stars_earned == 1
