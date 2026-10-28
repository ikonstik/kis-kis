import structlog
from typing import List, Dict, Optional, AsyncGenerator
from gigachat import GigaChat
from gigachat.models import Chat, Messages, MessagesRole
from app.config import settings
import base64


logger = structlog.get_logger()

role_map = {
    "system": MessagesRole.SYSTEM,
    "user": MessagesRole.USER,
    "assistant": MessagesRole.ASSISTANT,
}

class GigaChatService:

    def __init__(self):
        auth_string = f"{settings.gigachat_client_id}:{settings.gigachat_client_secret}"
        
        credentials = base64.b64encode(auth_string.encode("utf-8")).decode("utf-8")
        
        self.client = GigaChat(
            credentials=credentials,
            scope=settings.gigachat_scope,
            verify_ssl_certs=settings.gigachat_verify_ssl_certs,
            model=settings.gigachat_model,
            timeout=60.0,
            max_retries=2,
        )

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> tuple[str, int]:
        logger.info(
            "Sending request to GigaChat",
            model=settings.gigachat_model,
            message_count=len(messages),
            temperature=temperature,
            max_tokens=max_tokens,
        )

        try:
            gigachat_messages = []
            for msg in messages:
                role = role_map.get(msg["role"], MessagesRole.USER)
                gigachat_messages.append(Messages(role=role, content=msg["content"]))

            chat_request = Chat(
                model=settings.gigachat_model,
                messages=gigachat_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            response = await self.client.achat(chat_request)

            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens if response.usage else 0

            logger.info(
                "GigaChat response received",
                response_length=len(content),
                tokens_used=tokens_used,
            )

            return content, tokens_used

        except Exception as e:
            logger.error("GigaChat request failed", error=str(e), exc_info=True)
            raise

    async def stream_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048,
    ) -> AsyncGenerator[tuple[str, Optional[int]], None]:
        logger.info(
            "Starting streaming from GigaChat",
            model=settings.gigachat_model,
            message_count=len(messages),
        )

        try:
            gigachat_messages = []
            for msg in messages:
                role = role_map.get(msg["role"], MessagesRole.USER)
                gigachat_messages.append(Messages(role=role, content=msg["content"]))

            chat_request = Chat(
                model=settings.gigachat_model,
                messages=gigachat_messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            async for chunk in self.client.astream(chat_request):
                content = ""
                if chunk.choices and chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                usage = getattr(chunk, "usage", None)
                tokens_used = (
                    getattr(usage, "total_tokens", None) if usage is not None else None
                )
                if content or tokens_used is not None:
                    yield content, tokens_used

        except Exception as e:
            logger.error("GigaChat streaming failed", error=str(e), exc_info=True)
            raise

    async def close(self):
        """Close the client connection."""
        await self.client.aclose()



_gigachat_service: Optional[GigaChatService] = None


async def get_gigachat_service() -> GigaChatService:
    global _gigachat_service
    if _gigachat_service is None:
        _gigachat_service = GigaChatService()
    return _gigachat_service


async def close_gigachat_service():
    global _gigachat_service
    if _gigachat_service:
        await _gigachat_service.close()
        _gigachat_service = None
