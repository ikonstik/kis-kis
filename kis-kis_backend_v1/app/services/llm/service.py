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

    def _build_system_prompt(
        self,
        child_name: str,
        grade: Optional[int] = None,
        content_filter_mode: str = "school",
        custom_content_rule: Optional[str] = None,
    ) -> str:
        if grade is None:
            grade_context = "как будто я школьник"
            tasks_context = "на уровне школьной программы"
        else:
            grade_context = f"как будто я учусь в {grade} классе"
            tasks_context = "на уровне школьной программы указанного класса"

        prompt = f"""Мое имя {child_name}.
Учитывай предыдущие сообщения в этом диалоге. Если ребёнок продолжает тему, уточняет или ссылается на прошлый ответ — отвечай с учётом контекста, не повторяй уже сказанное.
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
        return self._apply_parent_rules(prompt, content_filter_mode, custom_content_rule)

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

    def _build_conversation_messages(
        self,
        system_prompt: str,
        conversation_history: List[Dict[str, str]],
        user_message: str,
    ) -> List[Dict[str, str]]:
        messages = [
            {"role": "system", "content": system_prompt},
        ]
        messages.extend(conversation_history[-CHAT_CONTEXT_MESSAGE_LIMIT:])
        messages.append({"role": "user", "content": user_message})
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

            system_prompt = self._build_system_prompt(
                child_name,
                grade,
                content_filter_mode=content_filter_mode,
                custom_content_rule=custom_content_rule,
            )
            messages = self._build_conversation_messages(
                system_prompt=system_prompt,
                conversation_history=conversation_history,
                user_message=user_message,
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

            system_prompt = self._build_system_prompt(
                child_name,
                grade,
                content_filter_mode=content_filter_mode,
                custom_content_rule=custom_content_rule,
            )
            messages = self._build_conversation_messages(
                system_prompt=system_prompt,
                conversation_history=conversation_history,
                user_message=user_message,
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
