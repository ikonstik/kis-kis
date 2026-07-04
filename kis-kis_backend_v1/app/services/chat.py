import structlog
import time
from collections.abc import AsyncIterator
from datetime import datetime
from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.chat_access import ChatAccess
from app.core.exceptions import (
    UserNotFoundError,
    ChildNotFoundError,
    ChatSessionNotFoundError,
    DatabaseError,
)
from app.core.datetime_utils import utc_now
from app.core.transactions import TransactionMixin
from app.repositories.user_repo import UserRepository
from app.repositories.child_repo import ChildRepository
from app.repositories.chat_session_repo import ChatSessionRepository
from app.repositories.message_repo import MessageRepository
from app.schemas.chat_session import ChatSessionCreate, ChatSessionResponse
from app.schemas.chat_session import ChatSessionUpdate
from app.schemas.child import ChildResponse
from app.schemas.message import MessageCreate, MessageResponse, MessageListResponse
from app.services.llm.service import LLMService

logger = structlog.get_logger()


class ChatService(TransactionMixin):
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.child_repo = ChildRepository(db)
        self.session_repo = ChatSessionRepository(db)
        self.message_repo = MessageRepository(db)

    async def _verify_child_access(
        self,
        child_id: UUID,
        access: ChatAccess,
    ) -> None:
        if access.is_child_session:
            if access.scoped_child_id != child_id:
                raise ChildNotFoundError("Child not found for this session")
            child = await self.child_repo.get_by_id(child_id)
            if not child:
                raise ChildNotFoundError(f"Child with id {child_id} not found")
            return

        parent = await self.user_repo.get_by_firebase_uid(access.firebase_uid)
        if not parent:
            raise UserNotFoundError(
                f"User with firebase_uid {access.firebase_uid} not found"
            )

        child = await self.child_repo.get_by_id(child_id)
        if not child:
            raise ChildNotFoundError(f"Child with id {child_id} not found")
        if child.parent_id != parent.id:
            raise ChildNotFoundError("Child not found for this parent")

    async def get_child_by_id(self, child_id: UUID):
        child = await self.child_repo.get_by_id(child_id)
        if not child:
            raise ChildNotFoundError(f"Child with id {child_id} not found")
        return child

    async def get_child_profile(
        self,
        child_id: UUID,
        access: ChatAccess,
    ) -> ChildResponse:
        await self._verify_child_access(child_id, access)
        child = await self.child_repo.get_by_id(child_id)
        if not child:
            raise ChildNotFoundError(f"Child with id {child_id} not found")
        return ChildResponse.model_validate(child)

    async def get_conversation_history(self, session_id: UUID, limit: int = 10) -> List:
        return await self.message_repo.get_page(session_id, limit=limit)

    async def create_session(
        self,
        child_id: UUID,
        access: ChatAccess,
        session_data: ChatSessionCreate,
    ) -> ChatSessionResponse:
        logger.info(
            "Creating chat session", child_id=str(child_id), title=session_data.title
        )

        try:
            await self._verify_child_access(child_id, access)

            active_session = await self.session_repo.get_active_by_child_id(child_id)
            if active_session:
                await self.session_repo.update(active_session.id, {"is_active": False})

            create_dict = session_data.model_dump(exclude_unset=True)
            create_dict["child_id"] = child_id
            create_dict["is_active"] = True

            session = await self.session_repo.create(create_dict)
            session = await self._commit_and_refresh(session)

            logger.info("Chat session created successfully", session_id=str(session.id))
            return ChatSessionResponse.model_validate(session)

        except (UserNotFoundError, ChildNotFoundError):
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to create chat session",
                error=str(e),
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to create chat session: {e}") from e

    async def get_sessions(
        self,
        child_id: UUID,
        access: ChatAccess,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[ChatSessionResponse], int, bool]:
        logger.info("Fetching chat sessions", child_id=str(child_id))

        try:
            await self._verify_child_access(child_id, access)
            sessions, total = await self.session_repo.get_by_child_id_paginated(
                child_id, limit=limit, offset=offset
            )
            has_more = offset + len(sessions) < total

            logger.info("Chat sessions fetched", count=len(sessions), total=total)
            return (
                [ChatSessionResponse.model_validate(session) for session in sessions],
                total,
                has_more,
            )

        except (UserNotFoundError, ChildNotFoundError):
            raise
        except Exception as e:
            logger.error(
                "Failed to fetch chat sessions",
                error=str(e),
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to fetch chat sessions: {e}") from e

    async def update_session(
        self,
        session_id: UUID,
        access: ChatAccess,
        session_data: ChatSessionUpdate,
    ) -> ChatSessionResponse:
        logger.info("Updating chat session", session_id=str(session_id))

        try:
            session = await self.session_repo.get_by_id(session_id)
            if not session:
                raise ChatSessionNotFoundError(f"Session {session_id} not found")

            await self._verify_child_access(session.child_id, access)

            update_data = session_data.model_dump(exclude_unset=True)
            updated_session = await self.session_repo.update(session_id, update_data)
            updated_session = await self._commit_and_refresh(updated_session)

            return ChatSessionResponse.model_validate(updated_session)
        except (UserNotFoundError, ChildNotFoundError, ChatSessionNotFoundError):
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to update chat session",
                error=str(e),
                session_id=str(session_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to update chat session: {e}") from e

    async def get_or_create_active_session(
        self,
        child_id: UUID,
        access: ChatAccess,
        session_id: Optional[UUID] = None,
        session_title: Optional[str] = None,
    ) -> ChatSessionResponse:
        logger.info(
            "Getting or creating active session",
            child_id=str(child_id),
            session_id=str(session_id) if session_id else None,
        )

        try:
            await self._verify_child_access(child_id, access)

            if session_id:
                session = await self.session_repo.get_by_id(session_id)
                if not session:
                    raise ChatSessionNotFoundError(f"Session {session_id} not found")
                if session.child_id != child_id:
                    raise ChatSessionNotFoundError("Session not found for this child")
                return ChatSessionResponse.model_validate(session)

            if session_title is not None:
                session_data = ChatSessionCreate(title=session_title)
                return await self.create_session(child_id, access, session_data)

            active_session = await self.session_repo.get_active_by_child_id(child_id)
            if active_session:
                return ChatSessionResponse.model_validate(active_session)

            session_data = ChatSessionCreate(title=session_title or "New Chat")
            return await self.create_session(child_id, access, session_data)

        except (UserNotFoundError, ChildNotFoundError, ChatSessionNotFoundError):
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to get or create active session",
                error=str(e),
                child_id=str(child_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to get active session: {e}") from e

    async def _add_message_in_transaction(
        self,
        session_id: UUID,
        message_data: MessageCreate,
        role: str,
        model_used: str = "gigachat",
        tokens_used: Optional[int] = None,
    ) -> MessageResponse:
        session = await self.session_repo.get_by_id(session_id)
        if not session:
            raise ChatSessionNotFoundError(f"Session {session_id} not found")

        message = await self.message_repo.create(
            {
                "chat_session_id": session_id,
                "role": role,
                "content": message_data.content,
                "model_used": model_used,
                "tokens_used": tokens_used,
            }
        )
        await self.session_repo.update(
            session_id, {"updated_at": utc_now()}
        )
        return MessageResponse.model_validate(message)

    async def send_message(
        self,
        child_id: UUID,
        access: ChatAccess,
        user_message: str,
        llm_service: LLMService,
        session_id: Optional[UUID] = None,
        session_title: Optional[str] = None,
    ) -> Tuple[str, UUID, int, int]:
        start_time = time.time()

        try:
            await self._verify_child_access(child_id, access)

            session = await self.get_or_create_active_session(
                child_id=child_id,
                access=access,
                session_id=session_id,
                session_title=session_title,
            )

            history_messages = await self.message_repo.get_page(session.id, limit=10)
            conversation_history = [
                {"role": msg.role, "content": msg.content}
                for msg in history_messages
            ]

            child = await self.child_repo.get_by_id(child_id)

            await self._add_message_in_transaction(
                session_id=session.id,
                message_data=MessageCreate(content=user_message),
                role="user",
            )

            response_content, tokens_used = await llm_service.generate_response(
                child_name=child.name,
                grade=child.grade,
                conversation_history=conversation_history,
                user_message=user_message,
            )

            await self._add_message_in_transaction(
                session_id=session.id,
                message_data=MessageCreate(content=response_content),
                role="assistant",
                model_used="gigachat",
                tokens_used=tokens_used,
            )

            await self._commit()

            processing_time_ms = int((time.time() - start_time) * 1000)
            logger.info(
                "Message processed with LLM",
                session_id=str(session.id),
                tokens_used=tokens_used,
            )

            return response_content, session.id, tokens_used, processing_time_ms

        except (UserNotFoundError, ChildNotFoundError, ChatSessionNotFoundError):
            await self._rollback()
            raise
        except Exception as e:
            await self._rollback()
            logger.error("Failed to send message with LLM", error=str(e), exc_info=True)
            raise DatabaseError(f"Failed to send message: {e}") from e

    async def stream_message(
        self,
        child_id: UUID,
        access: ChatAccess,
        user_message: str,
        llm_service: LLMService,
        session_id: Optional[UUID] = None,
        session_title: Optional[str] = None,
    ) -> AsyncIterator[Tuple[str, bool, Optional[UUID], Optional[int]]]:
        active_session_id: Optional[UUID] = None
        tokens_used = 0

        try:
            await self._verify_child_access(child_id, access)

            session = await self.get_or_create_active_session(
                child_id=child_id,
                access=access,
                session_id=session_id,
                session_title=session_title,
            )
            active_session_id = session.id

            history_messages = await self.message_repo.get_page(session.id, limit=10)
            conversation_history = [
                {"role": msg.role, "content": msg.content}
                for msg in history_messages
            ]

            child = await self.child_repo.get_by_id(child_id)

            await self._add_message_in_transaction(
                session_id=session.id,
                message_data=MessageCreate(content=user_message),
                role="user",
            )

            full_parts: list[str] = []
            async for chunk in llm_service.stream_response(
                child_name=child.name,
                grade=child.grade,
                conversation_history=conversation_history,
                user_message=user_message,
            ):
                full_parts.append(chunk)
                yield chunk, False, active_session_id, None

            response_content = "".join(full_parts)
            await self._add_message_in_transaction(
                session_id=session.id,
                message_data=MessageCreate(content=response_content),
                role="assistant",
                model_used="gigachat",
                tokens_used=0,
            )
            await self._commit()

            yield "", True, active_session_id, tokens_used

        except (UserNotFoundError, ChildNotFoundError, ChatSessionNotFoundError):
            await self._rollback()
            raise
        except Exception as e:
            await self._rollback()
            logger.error("Failed to stream message", error=str(e), exc_info=True)
            raise DatabaseError(f"Failed to stream message: {e}") from e

    async def get_messages(
        self,
        session_id: UUID,
        child_id: UUID,
        access: ChatAccess,
        limit: int = 50,
        before_id: Optional[UUID] = None,
    ) -> MessageListResponse:
        logger.info(
            "Fetching messages",
            session_id=str(session_id),
            child_id=str(child_id),
        )

        try:
            await self._verify_child_access(child_id, access)

            session = await self.session_repo.get_by_id(session_id)
            if not session or session.child_id != child_id:
                raise ChatSessionNotFoundError("Session not found for this child")

            total = await self.message_repo.count_by_chat_session_id(session_id)
            messages = await self.message_repo.get_page(
                session_id, limit=limit, before_id=before_id
            )

            has_more = False
            next_before_id = None
            if messages:
                has_more = await self.message_repo.has_messages_before(
                    session_id, messages[0].id
                )
                if has_more:
                    next_before_id = messages[0].id

            logger.info(
                "Messages fetched",
                page_count=len(messages),
                total=total,
                has_more=has_more,
            )

            return MessageListResponse(
                messages=[MessageResponse.model_validate(m) for m in messages],
                total=total,
                session_id=session_id,
                session_title=session.title,
                limit=limit,
                has_more=has_more,
                next_before_id=next_before_id,
            )

        except (UserNotFoundError, ChildNotFoundError, ChatSessionNotFoundError):
            raise
        except Exception as e:
            logger.error(
                "Failed to fetch messages",
                error=str(e),
                session_id=str(session_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to fetch messages: {e}") from e

    async def delete_session(
        self,
        session_id: UUID,
        child_id: UUID,
        access: ChatAccess,
    ) -> bool:
        logger.info(
            "Deleting chat session",
            session_id=str(session_id),
            child_id=str(child_id),
        )

        try:
            await self._verify_child_access(child_id, access)

            session = await self.session_repo.get_by_id(session_id)
            if not session or session.child_id != child_id:
                raise ChatSessionNotFoundError("Session not found for this child")

            result = await self.session_repo.delete(session_id)
            await self._commit()

            if result:
                logger.info(
                    "Chat session deleted successfully", session_id=str(session_id)
                )

            return result

        except (UserNotFoundError, ChildNotFoundError, ChatSessionNotFoundError):
            raise
        except Exception as e:
            await self._rollback()
            logger.error(
                "Failed to delete chat session",
                error=str(e),
                session_id=str(session_id),
                exc_info=True,
            )
            raise DatabaseError(f"Failed to delete chat session: {e}") from e
