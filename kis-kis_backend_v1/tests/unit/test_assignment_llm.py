from unittest.mock import AsyncMock

import pytest

from app.services.llm.service import LLMService

pytestmark = pytest.mark.unit


@pytest.mark.asyncio
async def test_generate_assignment_tasks_parses_valid_json():
    service = LLMService()
    service.gigachat = AsyncMock()
    service.gigachat.chat_completion.return_value = (
        """
        {
          "title": "Дроби",
          "tasks": [
            {"prompt": "Что такое дробь?", "answer": "Определение дроби"},
            {"prompt": "Сравни 1/2 и 1/3", "answer": "1/2 больше"},
            {"prompt": "Приведи пример", "answer": "Корректный пример"},
            {"prompt": "Найди лишнее", "answer": "Верно указано лишнее"},
            {"prompt": "Реши пример", "answer": "Верный ход решения"}
          ]
        }
        """,
        100,
    )

    title, tasks = await service.generate_assignment_candidates(
        child_name="Аня",
        grade=5,
        chat_title="Дроби",
        parent_summary=None,
        conversation_excerpt="Обсуждали обыкновенные дроби.",
    )

    assert title == "Дроби"
    assert len(tasks) == 5
    assert tasks[1]["answer"] == "1/2 больше"
    assert tasks[1]["check_rubric"] == "1/2 больше"
    messages = service.gigachat.chat_completion.await_args.kwargs["messages"]
    prompt = "\n".join(message["content"] for message in messages)
    assert "не проси пересказать чат" in prompt
    assert "ровно 5" in prompt
    assert "ключ проверки смысла" in prompt
    assert "Аня" not in prompt
    assert "Имя:" not in prompt


@pytest.mark.asyncio
async def test_generate_assignment_tasks_uses_fallback_for_invalid_response():
    service = LLMService()
    service.gigachat = AsyncMock()
    service.gigachat.chat_completion.return_value = ("not-json", 0)

    title, tasks = await service.generate_assignment_candidates(
        child_name="Аня",
        grade=5,
        chat_title="Умножение",
        parent_summary="Таблица умножения",
        conversation_excerpt="Обсуждали умножение.",
    )

    assert title == "Задания: Умножение"
    assert len(tasks) == 5
    assert all(task["stars"] == 1 for task in tasks)


@pytest.mark.asyncio
async def test_check_assignment_accepts_equivalent_numeric_result():
    service = LLMService()
    service.gigachat = AsyncMock()

    result = await service.check_assignment_answer(
        child_name="Андрей",
        grade=3,
        task_prompt=(
            "Длина маршрута составила 15 км. Пешеход прошёл третью часть пути. "
            "Какой путь он преодолел?"
        ),
        check_rubric="треть от 15 км",
        child_answer="5 км",
    )

    assert result["correct"] is True
    service.gigachat.chat_completion.assert_not_awaited()


@pytest.mark.asyncio
async def test_check_assignment_accepts_rubric_result_without_same_wording():
    service = LLMService()
    service.gigachat = AsyncMock()

    result = await service.check_assignment_answer(
        child_name="Аня",
        grade=3,
        task_prompt="У вас было 12 конфет. Вы поделились половиной. Сколько осталось?",
        check_rubric="Осталось 6 конфет",
        child_answer="6",
    )

    assert result["correct"] is True
    service.gigachat.chat_completion.assert_not_awaited()


@pytest.mark.asyncio
async def test_check_assignment_does_not_accept_given_number_as_result():
    service = LLMService()
    service.gigachat = AsyncMock()
    service.gigachat.chat_completion.return_value = (
        '{"correct": false, "feedback": "Посчитай третью часть от 15."}',
        20,
    )

    result = await service.check_assignment_answer(
        child_name="Андрей",
        grade=3,
        task_prompt=(
            "Длина маршрута составила 15 км. Пешеход прошёл третью часть пути. "
            "Какой путь он преодолел?"
        ),
        check_rubric="треть от 15 км",
        child_answer="15",
    )

    assert result["correct"] is False
    service.gigachat.chat_completion.assert_awaited()


@pytest.mark.asyncio
async def test_check_assignment_sends_meaning_not_wording_prompt():
    service = LLMService()
    service.gigachat = AsyncMock()
    service.gigachat.chat_completion.return_value = (
        '{"correct": true, "feedback": "Верно, своими словами."}',
        20,
    )

    result = await service.check_assignment_answer(
        child_name="Аня",
        grade=3,
        task_prompt="Объясни, что такое дробь.",
        check_rubric="Числитель показывает части, знаменатель — на сколько делили.",
        child_answer="Это когда целое делят на равные части",
    )

    assert result["correct"] is True
    messages = service.gigachat.chat_completion.await_args.kwargs["messages"]
    prompt = "\n".join(message["content"] for message in messages)
    assert "не совпадение формулировки" in prompt
    assert "не текст, который ребёнок обязан повторить" in prompt
    assert "ход мысли" in prompt
    assert "Аня" not in prompt


@pytest.mark.asyncio
async def test_check_assignment_answer_parses_boolean_and_feedback():
    service = LLMService()
    service.gigachat = AsyncMock()
    service.gigachat.chat_completion.return_value = (
        '{"correct": true, "feedback": "Отлично!"}',
        20,
    )

    result = await service.check_assignment_answer(
        child_name="Аня",
        grade=3,
        task_prompt="Сколько будет 2 + 2?",
        check_rubric="Ответ равен четырём",
        child_answer="4",
    )

    assert result == {"correct": True, "feedback": "Отлично!"}


@pytest.mark.asyncio
async def test_check_assignment_answer_fails_closed_when_llm_is_unavailable():
    service = LLMService()
    service.gigachat = AsyncMock()
    service.gigachat.chat_completion.side_effect = RuntimeError("LLM down")

    result = await service.check_assignment_answer(
        child_name="Аня",
        grade=3,
        task_prompt="Сколько будет 2 + 2?",
        check_rubric="Ответ равен четырём",
        child_answer="4",
    )

    assert result["correct"] is False
    assert "Не получилось проверить" in result["feedback"]


@pytest.mark.asyncio
async def test_check_assignment_answer_normalizes_third_person_label():
    service = LLMService()
    service.gigachat = AsyncMock()
    service.gigachat.chat_completion.return_value = (
        '{"correct": false, "feedback": "Ребёнок должен проверить вычисление."}',
        20,
    )

    result = await service.check_assignment_answer(
        child_name="Аня",
        grade=3,
        task_prompt="Сколько будет 2 + 2?",
        check_rubric="Ответ равен четырём",
        child_answer="5",
    )

    assert "реб" not in result["feedback"].lower()
    assert "учен" not in result["feedback"].lower()
    assert result["feedback"] == "Проверь ход решения и попробуй ещё раз."


@pytest.mark.asyncio
async def test_skip_explanation_prompt_requires_direct_safe_tone():
    service = LLMService()
    service.gigachat = AsyncMock()
    service.gigachat.chat_completion.return_value = (
        "Ученик складывает 2 и 2.",
        20,
    )

    result = await service.explain_assignment_task(
        child_name="Аня",
        grade=3,
        task_prompt="Сколько будет 2 + 2?",
        check_rubric="Ответ равен четырём",
    )

    assert result == (
        "Посмотри на условие ещё раз и примени указанное в нём правило по шагам."
    )
