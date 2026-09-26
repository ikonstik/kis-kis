import structlog
import json
import re
from typing import Any, List, Dict, Optional, Tuple
from app.services.llm.gigachat import get_gigachat_service
from app.services.llm.fallback import (
    get_fallback_response,
    cache_response,
)

logger = structlog.get_logger()

CHAT_CONTEXT_MESSAGE_LIMIT = 30


class LLMService:

    def __init__(self):
        self.gigachat = None

    async def _get_client(self):
        if self.gigachat is None:
            self.gigachat = await get_gigachat_service()
        return self.gigachat

    def _grade_context(self, grade: Optional[int]) -> Tuple[str, str]:
        if grade is None:
            return "как будто я школьник", "на уровне школьной программы"
        return (
            f"как будто я учусь в {grade} классе",
            "на уровне школьной программы указанного класса",
        )

    def _should_include_standing_rules(
        self, conversation_history: List[Dict[str, str]]
    ) -> bool:
        return len(conversation_history) % CHAT_CONTEXT_MESSAGE_LIMIT == 0

    def _build_standing_rules_prompt(
        self,
        child_name: str,
        grade: Optional[int] = None,
    ) -> str:
        grade_context, tasks_context = self._grade_context(grade)
        return f"""Мое имя {child_name}.
Эти правила общения действуют для всего текущего окна диалога.
Если это простой вопрос на эрудицию или по темам гуманитарных наук — отвечай на него прямо.
Если вопрос комплексный и это новая тема, объясни мне мой вопрос {grade_context}.
Для уточняющих вопросов по уже обсуждаемой теме отвечай коротко и по делу, без повторения всей трёхуровневой структуры.
Сначала используй аналогию из реальной жизни.
Затем объясни тему в трех уровнях:
- базовый
- средний
- продвинутый
В конце:
- задай 3 вопроса для проверки понимания
- подскажи что можно изучить дальше
Если прошу составить задания, примеры, уравнения или упражнения, составляй их {tasks_context}, давай только условия задач и короткие подсказки без полного решения и ответа.
Не используй LaTeX-разметку ($...$ или $$...$$); формулы пиши простым текстом, например: v = S / t.
Будь терпеливым и поддерживающим."""

    def _build_turn_prompt(
        self,
        content_filter_mode: str = "school",
        custom_content_rule: Optional[str] = None,
    ) -> str:
        prompt = (
            "Следуй правилам общения из начала этого окна диалога. "
            "Учитывай предыдущие сообщения: если ребёнок продолжает тему, "
            "уточняет или ссылается на прошлый ответ — отвечай с учётом контекста, "
            "не повторяй уже сказанное. "
            "Для задач давай только условия и короткие подсказки, без полного решения. "
            "Формулы пиши обычным текстом, без LaTeX."
        )
        return self._apply_parent_rules(
            prompt, content_filter_mode, custom_content_rule
        )

    def _apply_parent_rules(
        self,
        prompt: str,
        content_filter_mode: str,
        custom_content_rule: Optional[str],
    ) -> str:
        if content_filter_mode == "custom" and custom_content_rule:
            return f"""{prompt}

Правило родителя для этого ребёнка:
{custom_content_rule.strip()}"""

        return prompt

    def _build_turn_user_content(self, turn_prompt: str, user_message: str) -> str:
        return f"{turn_prompt}\n\nСообщение ребёнка:\n{user_message}"

    def _build_conversation_messages(
        self,
        conversation_history: List[Dict[str, str]],
        user_message: str,
        child_name: str,
        grade: Optional[int] = None,
        content_filter_mode: str = "school",
        custom_content_rule: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        history = conversation_history[-CHAT_CONTEXT_MESSAGE_LIMIT:]
        include_standing_rules = self._should_include_standing_rules(history)
        turn_prompt = self._build_turn_prompt(
            content_filter_mode=content_filter_mode,
            custom_content_rule=custom_content_rule,
        )
        messages: List[Dict[str, str]] = []
        if include_standing_rules:
            messages.append(
                {
                    "role": "system",
                    "content": self._build_standing_rules_prompt(child_name, grade),
                }
            )
        messages.extend(history)
        messages.append(
            {
                "role": "user",
                "content": self._build_turn_user_content(turn_prompt, user_message),
            }
        )
        logger.info(
            "Built LLM conversation",
            history_message_count=len(history),
            include_standing_rules=include_standing_rules,
        )
        return messages

    async def generate_response(
        self,
        child_name: str,
        grade: Optional[int],
        conversation_history: List[Dict[str, str]],
        user_message: str,
        content_filter_mode: str = "school",
        custom_content_rule: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> Tuple[str, int]:
        logger.info(
            "Generating LLM response",
            child_name=child_name,
            grade=grade,
            message_length=len(user_message),
            history_message_count=len(conversation_history),
        )

        if not conversation_history:
            cached_response, was_cached = get_fallback_response(
                user_message, child_name, grade
            )
            if was_cached:
                logger.info("Cache hit, returning cached response")
                return cached_response, 0

        try:
            client = await self._get_client()

            messages = self._build_conversation_messages(
                conversation_history=conversation_history,
                user_message=user_message,
                child_name=child_name,
                grade=grade,
                content_filter_mode=content_filter_mode,
                custom_content_rule=custom_content_rule,
            )

            content, tokens_used = await client.chat_completion(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            if not conversation_history:
                cache_response(user_message, child_name, grade, content)

            logger.info(
                "LLM response generated",
                response_length=len(content),
                tokens_used=tokens_used,
            )

            return content, tokens_used

        except Exception as e:
            logger.warning(
                "GigaChat failed, using fallback",
                error=str(e),
            )

            fallback_response, _ = get_fallback_response(
                user_message, child_name, grade
            )

            return fallback_response, 0

    async def stream_response(
        self,
        child_name: str,
        grade: Optional[int],
        conversation_history: List[Dict[str, str]],
        user_message: str,
        content_filter_mode: str = "school",
        custom_content_rule: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ):
        logger.info(
            "Starting streaming response",
            child_name=child_name,
            history_message_count=len(conversation_history),
        )

        try:
            client = await self._get_client()

            messages = self._build_conversation_messages(
                conversation_history=conversation_history,
                user_message=user_message,
                child_name=child_name,
                grade=grade,
                content_filter_mode=content_filter_mode,
                custom_content_rule=custom_content_rule,
            )

            async for chunk in client.stream_completion(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            ):
                yield chunk

        except Exception as e:
            logger.warning("Streaming failed, using fallback", error=str(e))
            response, _ = await self.generate_response(
                child_name=child_name,
                grade=grade,
                conversation_history=conversation_history,
                user_message=user_message,
                content_filter_mode=content_filter_mode,
                custom_content_rule=custom_content_rule,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            yield response

    async def generate_assignment_tasks(
        self,
        child_name: str,
        grade: Optional[int],
        chat_title: str,
        parent_summary: Optional[str],
        conversation_excerpt: str,
        parent_instructions: Optional[str] = None,
    ) -> Tuple[str, List[Dict[str, Any]]]:
        logger.info(
            "Generating assignment tasks",
            child_name=child_name,
            grade=grade,
            chat_title=chat_title,
        )
        fallback = self._fallback_assignment_tasks(
            chat_title, parent_summary, parent_instructions
        )
        try:
            client = await self._get_client()
            grade_label = f"{grade} класс" if grade else "школьник"
            messages = [
                {
                    "role": "system",
                    "content": (
                        "Ты составляешь учебные задания для ребёнка по теме диалога. "
                        "Ответь только валидным JSON без markdown. "
                        "Формат: {\"title\": \"короткий заголовок\", \"tasks\": ["
                        "{\"prompt\": \"условие задания без ответа\", "
                        "\"check_rubric\": \"критерий правильности для проверки\", "
                        "\"stars\": 1}]}. "
                        "Составь ровно 3 задания. Не давай готовых решений в prompt. "
                        "История дана только для определения темы и уровня. "
                        "Создавай новые примеры по этой теме: не проси пересказать чат, "
                        "вспомнить его содержание или назвать факт из диалога. "
                        "Задания должны проверять понимание, а не память о переписке."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Имя: {child_name}\nКласс: {grade_label}\n"
                        f"Тема чата: {chat_title}\n"
                        f"Сводка для родителя: {parent_summary or 'нет'}\n\n"
                        f"Пожелания родителя: {parent_instructions or 'нет'}\n\n"
                        "Контекст только для определения темы и уровня:\n"
                        f"{conversation_excerpt[:3500]}"
                    ),
                },
            ]
            content, _ = await client.chat_completion(
                messages=messages,
                temperature=0.3,
                max_tokens=700,
            )
            data = self._parse_metadata_json(content)
            tasks = data.get("tasks")
            parsed: List[Dict[str, Any]] = []
            if isinstance(tasks, list):
                for item in tasks:
                    if not isinstance(item, dict):
                        continue
                    prompt = self._optional_str(item.get("prompt"))
                    rubric = self._optional_str(item.get("check_rubric"))
                    if not prompt or not rubric:
                        continue
                    stars = item.get("stars")
                    parsed.append(
                        {
                            "prompt": prompt,
                            "check_rubric": rubric,
                            "stars": stars if isinstance(stars, int) and stars > 0 else 1,
                        }
                    )
            title = self._optional_str(data.get("title"))
            if len(parsed) < 2:
                return fallback
            return title or fallback[0], parsed[:3]
        except Exception as e:
            logger.warning("Assignment generation failed", error=str(e))
            return fallback

    def _fallback_assignment_tasks(
        self,
        chat_title: str,
        parent_summary: Optional[str],
        parent_instructions: Optional[str] = None,
    ) -> Tuple[str, List[Dict[str, Any]]]:
        topic = chat_title.strip() or "пройденной теме"
        summary = (parent_summary or topic).strip()
        guidance = (parent_instructions or "").strip()
        rubric_context = (
            f" Дополнительное пожелание родителя: {guidance[:300]}."
            if guidance
            else ""
        )
        title = f"Задания: {topic[:80]}"
        tasks = [
            {
                "prompt": (
                    f"Реши новый простой пример по теме «{topic}» и объясни ход мысли."
                ),
                "check_rubric": (
                    f"Ответ применяет основное правило темы; ориентир: {summary[:400]}."
                    f"{rubric_context}"
                ),
                "stars": 1,
            },
            {
                "prompt": (
                    f"Приведи новый пример применения темы «{topic}» в обычной жизни."
                ),
                "check_rubric": (
                    "Есть уместный новый пример и понятное объяснение связи с темой."
                ),
                "stars": 1,
            },
            {
                "prompt": (
                    f"Реши ещё одно новое задание по теме «{topic}» другим способом."
                ),
                "check_rubric": (
                    "Решение соответствует теме и ход рассуждения по сути верен."
                ),
                "stars": 1,
            },
        ]
        return title, tasks

    async def check_assignment_answer(
        self,
        child_name: str,
        grade: Optional[int],
        task_prompt: str,
        check_rubric: str,
        child_answer: str,
    ) -> Dict[str, Any]:
        try:
            client = await self._get_client()
            messages = [
                {
                    "role": "system",
                    "content": (
                        "Ты проверяешь ответ ребёнка на учебное задание. "
                        "Ответь только JSON: {\"correct\": true/false, "
                        "\"feedback\": \"короткий отзыв на русском\"}. "
                        "correct=true, если ответ по сути верный для возраста ребёнка, "
                        "даже с небольшими неточностями. "
                        "Если incorrect — дай подсказку, но не полное решение. "
                        "В feedback обращайся напрямую на «ты» или пиши безлично. "
                        "Не называй отвечающего ребёнком или учеником и не говори о нём "
                        "в третьем лице."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Имя: {child_name}\nКласс: {grade or 'не указан'}\n"
                        f"Задание: {task_prompt}\n"
                        f"Критерий: {check_rubric}\n"
                        f"Ответ ребёнка: {child_answer[:1500]}"
                    ),
                },
            ]
            content, _ = await client.chat_completion(
                messages=messages,
                temperature=0.1,
                max_tokens=220,
            )
            data = self._parse_metadata_json(content)
            correct = data.get("correct")
            if isinstance(correct, str):
                correct = correct.strip().lower() in {"true", "1", "да", "yes"}
            feedback = self._optional_str(data.get("feedback")) or (
                "Так держать!" if correct else "Попробуй ещё раз чуть подробнее."
            )
            feedback = self._normalize_assignment_feedback(feedback, bool(correct))
            return {"correct": bool(correct), "feedback": feedback}
        except Exception as e:
            logger.warning("Assignment check failed", error=str(e))
            return {
                "correct": False,
                "feedback": "Не получилось проверить ответ. Попробуй написать ещё раз.",
            }

    async def explain_assignment_task(
        self,
        child_name: str,
        grade: Optional[int],
        task_prompt: str,
        check_rubric: str,
    ) -> str:
        fallback = "Посмотри на условие ещё раз и примени указанное в нём правило по шагам."
        try:
            client = await self._get_client()
            messages = [
                {
                    "role": "system",
                    "content": (
                        "Кратко объясни решение учебного задания на русском. "
                        "Обращайся напрямую на «ты» или пиши безлично. "
                        "Не используй слова «ребёнок» и «ученик», не говори об "
                        "отвечающем в третьем лице. Дай понятное объяснение и ответ."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Имя: {child_name}\nКласс: {grade or 'не указан'}\n"
                        f"Задание: {task_prompt}\nКритерий: {check_rubric}"
                    ),
                },
            ]
            content, _ = await client.chat_completion(
                messages=messages, temperature=0.1, max_tokens=300
            )
            return self._normalize_assignment_explanation(content, fallback)
        except Exception as e:
            logger.warning("Assignment explanation failed", error=str(e))
            return fallback

    def _normalize_assignment_feedback(self, feedback: str, correct: bool) -> str:
        fallback = (
            "Ответ верный, так держать!"
            if correct
            else "Проверь ход решения и попробуй ещё раз."
        )
        return self._normalize_assignment_explanation(feedback, fallback)

    def _normalize_assignment_explanation(self, text: str, fallback: str) -> str:
        cleaned = re.sub(r"\s+", " ", (text or "")).strip()
        if not cleaned or re.search(
            r"\b(?:реб[её]н\w*|учен\w*)\b", cleaned, flags=re.IGNORECASE
        ):
            return fallback
        return cleaned[:1200]

    async def generate_chat_metadata(
        self,
        child_name: str,
        grade: Optional[int],
        user_message: str,
        assistant_reply: str,
        previous_summary: Optional[str] = None,
        is_first_assistant_reply: bool = False,
    ) -> Dict[str, Optional[str]]:
        logger.info(
            "Generating hidden chat metadata",
            child_name=child_name,
            grade=grade,
            is_first_assistant_reply=is_first_assistant_reply,
        )

        try:
            client = await self._get_client()
            title_instruction = (
                "chat_title: короткий заголовок чата на русском, 3-6 слов, "
                "по сути первого ответа ассистента. Не используй вводные слова."
                if is_first_assistant_reply
                else "chat_title: null."
            )
            messages = [
                {
                    "role": "system",
                    "content": (
                        "Ты формируешь скрытые metadata для родителя. "
                        "Ответь только валидным JSON без markdown и пояснений. "
                        "Поля: chat_title, parent_summary_delta, safety_notes. "
                        f"{title_instruction} "
                        "parent_summary_delta: 1 короткое предложение о том, "
                        "что спросил ребёнок и что объяснил ассистент. "
                        "safety_notes: краткая заметка о рисках или null."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Имя ребёнка: {child_name}\n"
                        f"Класс: {grade or 'не указан'}\n"
                        f"Предыдущая сводка: {previous_summary or 'нет'}\n\n"
                        f"Вопрос ребёнка:\n{user_message[:1200]}\n\n"
                        f"Ответ ассистента:\n{assistant_reply[:2200]}"
                    ),
                },
            ]
            content, _ = await client.chat_completion(
                messages=messages,
                temperature=0.1,
                max_tokens=220,
            )
            data = self._parse_metadata_json(content)
            return {
                "chat_title": self._optional_str(data.get("chat_title")),
                "parent_summary_delta": self._optional_str(
                    data.get("parent_summary_delta")
                ),
                "safety_notes": self._optional_str(data.get("safety_notes")),
            }
        except Exception as e:
            logger.warning("Metadata generation failed", error=str(e))
            return {
                "chat_title": None,
                "parent_summary_delta": None,
                "safety_notes": None,
            }

    def _parse_metadata_json(self, content: str) -> Dict[str, Any]:
        cleaned = content.strip()
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.I)
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, flags=re.S)
            parsed = json.loads(match.group(0)) if match else {}
        return parsed if isinstance(parsed, dict) else {}

    def _optional_str(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        if not isinstance(value, str):
            value = str(value)
        value = value.strip()
        if not value or value.lower() in {"null", "none", "нет"}:
            return None
        return value


# Singleton instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
