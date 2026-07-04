import structlog
from typing import List, Dict, Optional, Tuple
from app.services.llm.gigachat import get_gigachat_service
from app.services.llm.fallback import (
    get_fallback_response,
    cache_response,
)

logger = structlog.get_logger()


class LLMService:

    def __init__(self):
        self.gigachat = None

    async def _get_client(self):
        if self.gigachat is None:
            self.gigachat = await get_gigachat_service()
        return self.gigachat

    def _build_system_prompt(self, child_name: str, grade: Optional[int] = None) -> str:
        if grade is None:
            return f"""Ты — дружелюбный помощник для школьника по имени {child_name}.
Отвечай на вопросы понятно и доброжелательно.
Используй простые примеры, избегай сложных терминов без объяснения.
Если не знаешь ответ, честно скажи об этом.
Будь терпеливым и поддерживающим."""

        return f"""Ты — дружелюбный помощник для ученика {grade}-го класса по имени {child_name}.
Отвечай на вопросы, учитывая уровень знаний ученика {grade}-го класса.
Используй понятные примеры, соответствующие возрасту.
Избегай сложных терминов без объяснения.
Если вопрос выходит за рамки школьной программы, объясни его простыми словами.
Будь терпеливым и поддерживающим.
Помогай с домашними заданиями, но не давай готовые ответы — наводи на решение."""

    def _build_conversation_messages(
        self,
        system_prompt: str,
        conversation_history: List[Dict[str, str]],
        user_message: str,
    ) -> List[Dict[str, str]]:
        messages = [
            {"role": "system", "content": system_prompt},
        ]
        messages.extend(conversation_history[-10:])
        messages.append({"role": "user", "content": user_message})
        return messages

    async def generate_response(
        self,
        child_name: str,
        grade: Optional[int],
        conversation_history: List[Dict[str, str]],
        user_message: str,
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> Tuple[str, int]:
        logger.info(
            "Generating LLM response",
            child_name=child_name,
            grade=grade,
            message_length=len(user_message),
        )

        cached_response, was_cached = get_fallback_response(
            user_message, child_name, grade
        )
        if was_cached:
            logger.info("Cache hit, returning cached response")
            return cached_response, 0

        try:
            client = await self._get_client()

            system_prompt = self._build_system_prompt(child_name, grade)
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
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ):
        logger.info("Starting streaming response", child_name=child_name)

        try:
            client = await self._get_client()

            system_prompt = self._build_system_prompt(child_name, grade)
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
                temperature=temperature,
                max_tokens=max_tokens,
            )
            yield response


# Singleton instance
_llm_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
