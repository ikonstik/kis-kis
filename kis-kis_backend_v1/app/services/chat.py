import structlog
import re
import time
from collections.abc import AsyncIterator
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.chat_access import ChatAccess
from app.core.exceptions import (
    UserNotFoundError,
    ChildNotFoundError,
    ChatSessionNotFoundError,
    AssignmentNotFoundError,
    DatabaseError,
)
from app.core.datetime_utils import utc_now
from app.core.transactions import TransactionMixin
from app.repositories.user_repo import UserRepository
from app.repositories.child_repo import ChildRepository
from app.repositories.chat_session_repo import ChatSessionRepository
from app.repositories.message_repo import MessageRepository
from app.repositories.prefilter_hit_repo import PrefilterHitRepository
from app.schemas.chat_session import ChatSessionCreate, ChatSessionResponse
from app.schemas.chat_session import ChatSessionUpdate
from app.schemas.child import ChildProfileResponse
from app.schemas.assignment import AssignmentProgressResponse
from app.schemas.message import MessageCreate, MessageResponse, MessageListResponse
from app.services.assignment import AssignmentService
from app.services.content_safety import scan_input, scan_output
from app.services.llm.service import LLMService

logger = structlog.get_logger()

CHAT_HISTORY_MESSAGE_LIMIT = 30
class ChatService(TransactionMixin):
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.child_repo = ChildRepository(db)
        self.session_repo = ChatSessionRepository(db)
        self.message_repo = MessageRepository(db)
        self.prefilter_hit_repo = PrefilterHitRepository(db)
        self.assignment_service = AssignmentService(db)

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
            if child.token_version != access.child_token_version:
                raise ChildNotFoundError("Child session is no longer valid")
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
    ) -> ChildProfileResponse:
        await self._verify_child_access(child_id, access)
        child = await self.child_repo.get_by_id(child_id)
        if not child:
            raise ChildNotFoundError(f"Child with id {child_id} not found")
        return ChildProfileResponse.model_validate(child)

    async def get_conversation_history(
        self, session_id: UUID, limit: int = CHAT_HISTORY_MESSAGE_LIMIT
    ) -> List:
        return await self.message_repo.get_page(session_id, limit=limit)

    def _build_llm_conversation_history(self, history_messages: List) -> List[dict]:
        conversation_history = []
        for msg in history_messages:
            content = (msg.content or "").strip()
            if not content:
                continue
            if msg.role not in {"user", "assistant"}:
                continue
            conversation_history.append({"role": msg.role, "content": content})
        return conversation_history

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

            create_dict = session_data.model_dump(exclude_unset=True)
            kind = create_dict.get("kind") or "chat"
            active_session = await self.session_repo.get_active_by_child_id(
                child_id, kind=kind
            )
            if active_session:
                await self.session_repo.update(active_session.id, {"is_active": False})

            create_dict["child_id"] = child_id
            create_dict["is_active"] = True
            create_dict["kind"] = kind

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
        kind: str = "chat",
    ) -> Tuple[List[ChatSessionResponse], int, bool]:
        logger.info("Fetching chat sessions", child_id=str(child_id), kind=kind)

        try:
            await self._verify_child_access(child_id, access)
            sessions, total = await self.session_repo.get_by_child_id_paginated(
                child_id, limit=limit, offset=offset, kind=kind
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

            active_session = await self.session_repo.get_active_by_child_id(
                child_id, kind="chat"
            )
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

    def _prefilter_message(
        self,
        message: str,
        safety_level: str = "standard",
    ) -> Optional[Tuple[str, str]]:
        decision = scan_input(message, safety_level)
        if not decision:
            return None
        return decision.response, decision.category

    async def _record_safety_event(
        self,
        child,
        user_message: str,
        category: str,
        source: str = "input",
        action: str = "blocked",
    ) -> None:
        await self.prefilter_hit_repo.create(
            {
                "child_id": child.id,
                "parent_id": child.parent_id,
                "user_message": user_message,
                "matched_category": category,
                "source": source,
                "action": action,
            }
        )
        logger.warning(
            "Safety event",
            child_id=str(child.id),
            category=category,
            source=source,
            action=action,
        )

    def _build_session_title_from_answer(
        self,
        assistant_reply: str,
        user_message: str = "",
    ) -> str:
        cleaned = self._clean_metadata_text(assistant_reply)
        fallback = self._clean_metadata_text(user_message)
        if not cleaned and not fallback:
            return "Новый чат"

        candidate = self._extract_title_candidate(cleaned)
        if self._is_generic_title_candidate(candidate):
            candidate = self._extract_title_candidate(fallback)

        words = [
            word
            for word in candidate.split()
            if word.lower().strip(" ,.!?:;") not in self._title_stop_words()
        ][:6]
        title = " ".join(words).strip(" ,.!?:;—-")
        if not title:
            return "Новый чат"
        return title[:1].upper() + title[1:]

    def _extract_title_candidate(self, text: str) -> str:
        if not text:
            return ""

        sentences = [
            self._strip_title_noise(part)
            for part in re.split(r"(?<=[.!?])\s+", text)
            if part.strip()
        ]

        for sentence in sentences[:3]:
            topic_match = re.search(
                r"\b(?:о|об|про|по теме)\s+([^,.!?;:]{8,90})",
                sentence,
                flags=re.IGNORECASE,
            )
            if topic_match:
                return topic_match.group(1).strip()

            purpose_match = re.search(
                r"^чтобы\s+([^,.!?;:]{8,90})(?:,|\s+нужно|\s+надо|\s+следует|$)",
                sentence,
                flags=re.IGNORECASE,
            )
            if purpose_match:
                return purpose_match.group(1).strip()

            if len(sentence.split()) >= 3:
                return sentence

        return sentences[0] if sentences else text

    def _strip_title_noise(self, text: str) -> str:
        cleaned = text.strip(" ,.!?:;—-")
        noise_patterns = [
            r"^(конечно|хорошо|давай|отлично|смотри|да|нет)[,!.\s]+",
            r"^(я помогу|помогу|разберёмся|давай разберёмся)[\s:.-]+",
            r"^(вот\s+)?(краткий|подробный)?\s*(ответ|решение|объяснение)[\s:.-]+",
            r"^(сначала|для начала|важно понимать|нужно помнить)[\s,]+",
            r"^(в этом вопросе|в этой задаче|здесь)\s+",
        ]
        for pattern in noise_patterns:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE).strip()

        return re.split(r"[,;:—]", cleaned, maxsplit=1)[0].strip()

    def _is_generic_title_candidate(self, text: str) -> bool:
        words = text.split()
        if len(words) < 3:
            return True
        generic_starts = (
            "это",
            "нужно",
            "можно",
            "давай",
            "мы",
            "я",
            "ответ",
            "решение",
            "объяснение",
        )
        return text.lower().startswith(generic_starts)

    def _title_stop_words(self) -> set[str]:
        return {
            "это",
            "как",
            "что",
            "чтобы",
            "нужно",
            "надо",
            "можно",
            "давай",
            "давайте",
            "мы",
            "я",
            "ты",
            "для",
            "при",
        }

    def _clean_metadata_text(self, text: str) -> str:
        return (
            re.sub(r"\s+", " ", re.sub(r"[`*_#>\[\]()]|^\s*[-•]\s*", "", text))
            .strip()
        )

    def _build_parent_summary(
        self,
        previous_summary: Optional[str],
        user_message: str,
        assistant_reply: str,
    ) -> str:
        clean_question = self._clean_metadata_text(user_message)
        clean_answer = self._clean_metadata_text(assistant_reply)
        answer_sentence = next(
            (
                part.strip()
                for part in re.split(r"(?<=[.!?])\s+", clean_answer)
                if part.strip()
            ),
            clean_answer,
        )

        entry = (
            f"Ребёнок спросил: {clean_question[:180]}. "
            f"Ассистент объяснил: {answer_sentence[:240]}"
        ).strip()
        if not previous_summary:
            return entry

        combined = f"{previous_summary.strip()}\n{entry}"
        if len(combined) <= 1800:
            return combined
        return combined[-1800:].lstrip()

    async def _update_session_metadata(
        self,
        session_id: UUID,
        previous_summary: Optional[str],
        user_message: str,
        assistant_reply: str,
        is_first_assistant_reply: bool,
        child_name: str,
        grade: Optional[int],
        llm_service: LLMService,
        safety_notes: Optional[str] = None,
    ) -> Dict[str, str]:
        metadata = {
            "chat_title": None,
            "parent_summary_delta": None,
            "safety_notes": None,
        }
        if is_first_assistant_reply and not safety_notes:
            metadata = await llm_service.generate_chat_metadata(
                child_name=child_name,
                grade=grade,
                user_message=user_message,
                assistant_reply=assistant_reply,
                previous_summary=previous_summary,
                is_first_assistant_reply=is_first_assistant_reply,
            )
        summary_delta = metadata.get("parent_summary_delta")

        update_data = {
            "parent_summary": self._merge_parent_summary(
                previous_summary,
                summary_delta
                or self._build_parent_summary(None, user_message, assistant_reply),
            ),
        }
        if is_first_assistant_reply:
            update_data["title"] = (
                metadata.get("chat_title")
                or self._build_session_title_from_answer(assistant_reply, user_message)
            )

        combined_safety_notes = safety_notes or metadata.get("safety_notes")
        if combined_safety_notes:
            update_data["safety_notes"] = combined_safety_notes

        await self.session_repo.update(session_id, update_data)
        return update_data

    def _merge_parent_summary(
        self,
        previous_summary: Optional[str],
        summary_delta: str,
    ) -> str:
        if not previous_summary:
            return summary_delta.strip()
        combined = f"{previous_summary.strip()}\n{summary_delta.strip()}"
        if len(combined) <= 1800:
            return combined
        return combined[-1800:].lstrip()

    async def send_message(
        self,
        child_id: UUID,
        access: ChatAccess,
        user_message: str,
        llm_service: LLMService,
        session_id: Optional[UUID] = None,
        session_title: Optional[str] = None,
    ) -> Tuple[str, UUID, int, int, Optional[Dict[str, Any]]]:
        start_time = time.time()

        try:
            await self._verify_child_access(child_id, access)

            session = await self.get_or_create_active_session(
                child_id=child_id,
                access=access,
                session_id=session_id,
                session_title=session_title,
            )
            if session.kind == "assignment":
                reply, sid, meta = await self.assignment_service.submit_answer(
                    child_id=child_id,
                    session_id=session.id,
                    user_message=user_message,
                    llm_service=llm_service,
                )
                processing_time_ms = int((time.time() - start_time) * 1000)
                return reply, sid, 0, processing_time_ms, meta

            history_messages = await self.message_repo.get_page(
                session.id, limit=CHAT_HISTORY_MESSAGE_LIMIT
            )
            is_first_assistant_reply = not any(
                msg.role == "assistant" for msg in history_messages
            )
            conversation_history = self._build_llm_conversation_history(history_messages)

            child = await self.child_repo.get_by_id(child_id)
            if not child:
                raise ChildNotFoundError(f"Child with id {child_id} not found")

            await self._add_message_in_transaction(
                session_id=session.id,
                message_data=MessageCreate(content=user_message),
                role="user",
            )

            safety_notes = None
            prefilter_result = self._prefilter_message(
                user_message,
                child.safety_level,
            )
            if prefilter_result:
                blocked_response, matched_category = prefilter_result
                await self._record_safety_event(
                    child,
                    user_message,
                    matched_category,
                )
                response_content = blocked_response
                tokens_used = 0
                safety_notes = "Вопрос остановлен базовым фильтром безопасности."
            else:
                response_content, tokens_used = await llm_service.generate_response(
                    child_name=child.name,
                    grade=child.grade,
                    conversation_history=conversation_history,
                    user_message=user_message,
                    teaching_profile=child.teaching_profile,
                    custom_instructions=child.custom_instructions,
                )
                output_decision = scan_output(response_content)
                if output_decision:
                    await self._record_safety_event(
                        child,
                        user_message,
                        output_decision.category,
                        source="output",
                        action="replaced",
                    )
                    response_content = output_decision.response
                    safety_notes = "Ответ модели заменён фильтром безопасности."

            await self._add_message_in_transaction(
                session_id=session.id,
                message_data=MessageCreate(content=response_content),
                role="assistant",
                model_used="gigachat",
                tokens_used=tokens_used,
            )

            await self._update_session_metadata(
                session.id,
                session.parent_summary,
                user_message,
                response_content,
                is_first_assistant_reply,
                child_name=child.name,
                grade=child.grade,
                llm_service=llm_service,
                safety_notes=safety_notes,
            )

            await self._commit()

            processing_time_ms = int((time.time() - start_time) * 1000)
            logger.info(
                "Message processed with LLM",
                session_id=str(session.id),
                tokens_used=tokens_used,
            )

            return response_content, session.id, tokens_used, processing_time_ms, None

        except (
            UserNotFoundError,
            ChildNotFoundError,
            ChatSessionNotFoundError,
            AssignmentNotFoundError,
        ):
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
    ) -> AsyncIterator[Tuple[str, bool, Optional[UUID], Optional[int], Optional[Dict[str, Any]]]]:
        active_session_id: Optional[UUID] = None
        tokens_used: Optional[int] = None

        try:
            await self._verify_child_access(child_id, access)

            session = await self.get_or_create_active_session(
                child_id=child_id,
                access=access,
                session_id=session_id,
                session_title=session_title,
            )
            active_session_id = session.id
            if session.kind == "assignment":
                reply, sid, meta = await self.assignment_service.submit_answer(
                    child_id=child_id,
                    session_id=session.id,
                    user_message=user_message,
                    llm_service=llm_service,
                )
                yield reply, False, sid, None, None
                yield "", True, sid, 0, meta
                return

            history_messages = await self.message_repo.get_page(
                session.id, limit=CHAT_HISTORY_MESSAGE_LIMIT
            )
            is_first_assistant_reply = not any(
                msg.role == "assistant" for msg in history_messages
            )
            conversation_history = self._build_llm_conversation_history(history_messages)

            child = await self.child_repo.get_by_id(child_id)
            if not child:
                raise ChildNotFoundError(f"Child with id {child_id} not found")

            await self._add_message_in_transaction(
                session_id=session.id,
                message_data=MessageCreate(content=user_message),
                role="user",
            )

            full_parts: list[str] = []
            safety_notes = None
            prefilter_result = self._prefilter_message(
                user_message,
                child.safety_level,
            )
            if prefilter_result:
                blocked_response, matched_category = prefilter_result
                await self._record_safety_event(
                    child,
                    user_message,
                    matched_category,
                )
                safety_notes = "Вопрос остановлен базовым фильтром безопасности."
                full_parts.append(blocked_response)
            else:
                async for stream_item in llm_service.stream_response(
                    child_name=child.name,
                    grade=child.grade,
                    conversation_history=conversation_history,
                    user_message=user_message,
                    teaching_profile=child.teaching_profile,
                    custom_instructions=child.custom_instructions,
                ):
                    if isinstance(stream_item, tuple):
                        chunk, usage = stream_item
                        if usage is not None:
                            tokens_used = usage
                    else:
                        chunk = stream_item
                    full_parts.append(chunk)

            response_content = "".join(full_parts)
            if not prefilter_result:
                output_decision = scan_output(response_content)
                if output_decision:
                    await self._record_safety_event(
                        child,
                        user_message,
                        output_decision.category,
                        source="output",
                        action="replaced",
                    )
                    response_content = output_decision.response
                    safety_notes = "Ответ модели заменён фильтром безопасности."
            yield response_content, False, active_session_id, None, None
            await self._add_message_in_transaction(
                session_id=session.id,
                message_data=MessageCreate(content=response_content),
                role="assistant",
                model_used="gigachat",
                tokens_used=tokens_used,
            )
            session_metadata = await self._update_session_metadata(
                session.id,
                session.parent_summary,
                user_message,
                response_content,
                is_first_assistant_reply,
                child_name=child.name,
                grade=child.grade,
                llm_service=llm_service,
                safety_notes=safety_notes,
            )
            await self._commit()

            yield "", True, active_session_id, tokens_used, session_metadata

        except (
            UserNotFoundError,
            ChildNotFoundError,
            ChatSessionNotFoundError,
            AssignmentNotFoundError,
        ):
            await self._rollback()
            raise
        except Exception as e:
            await self._rollback()
            logger.error("Failed to stream message", error=str(e), exc_info=True)
            raise DatabaseError(f"Failed to stream message: {e}") from e

    async def get_assignment_progress(
        self,
        child_id: UUID,
        session_id: UUID,
        access: ChatAccess,
    ) -> AssignmentProgressResponse:
        await self._verify_child_access(child_id, access)
        return await self.assignment_service.get_progress(child_id, session_id)

    async def skip_assignment_task(
        self,
        child_id: UUID,
        session_id: UUID,
        access: ChatAccess,
        llm_service: LLMService,
    ) -> Tuple[str, AssignmentProgressResponse, dict]:
        await self._verify_child_access(child_id, access)
        return await self.assignment_service.skip_current_task(
            child_id, session_id, llm_service
        )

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
