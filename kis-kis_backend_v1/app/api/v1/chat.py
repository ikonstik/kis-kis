from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

from app.api.dependencies import get_chat_access, get_chat_service
from app.api.dependencies.auth import ensure_child_id_matches_access
from app.config import settings
from app.core.chat_access import ChatAccess
from app.core.exceptions import (
    ChildNotFoundError,
    ChatSessionNotFoundError,
    AssignmentNotFoundError,
    AssignmentSkipNotAllowedError,
    DatabaseError,
    ProcessingRestrictedError,
    UserNotFoundError,
)
from app.core.rate_limit import get_chat_rate_limit_key, limiter
from app.schemas.chat import ChatRequest, ChatResponse, StreamChunk
from app.schemas.assignment import (
    AssignmentProgressResponse,
    AssignmentSkipRequest,
    AssignmentSkipResponse,
)
from app.schemas.child import ChildProfileResponse
from app.schemas.chat_session import (
    ChatSessionCreate,
    ChatSessionResponse,
    ChatSessionListResponse,
    ChatSessionUpdate,
)
from app.schemas.message import MessageListResponse
from app.services.chat import ChatService
from app.services.llm.service import LLMService, get_llm_service

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.get("/profile", response_model=ChildProfileResponse)
@limiter.limit(settings.chat_rate_limit, key_func=get_chat_rate_limit_key)
async def get_child_profile(
    request: Request,
    access: ChatAccess = Depends(get_chat_access),
    chat_service: ChatService = Depends(get_chat_service),
) -> ChildProfileResponse:
    if not access.is_child_session or access.scoped_child_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Profile is only available for child sessions",
        )
    try:
        return await chat_service.get_child_profile(access.scoped_child_id, access)
    except (ChildNotFoundError, UserNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post(
    "/sessions", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED
)
@limiter.limit(settings.chat_rate_limit, key_func=get_chat_rate_limit_key)
async def create_session(
    request: Request,
    child_id: UUID,
    session_data: ChatSessionCreate,
    access: ChatAccess = Depends(get_chat_access),
    chat_service: ChatService = Depends(get_chat_service),
) -> ChatSessionResponse:
    ensure_child_id_matches_access(child_id, access)
    try:
        return await chat_service.create_session(child_id, access, session_data)
    except (ChildNotFoundError, UserNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.get("/sessions/{child_id}", response_model=ChatSessionListResponse)
@limiter.limit(settings.chat_rate_limit, key_func=get_chat_rate_limit_key)
async def get_sessions(
    request: Request,
    child_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    kind: str = Query(default="chat"),
    access: ChatAccess = Depends(get_chat_access),
    chat_service: ChatService = Depends(get_chat_service),
) -> ChatSessionListResponse:
    ensure_child_id_matches_access(child_id, access)
    try:
        sessions, total, has_more = await chat_service.get_sessions(
            child_id, access, limit=limit, offset=offset, kind=kind
        )
        return ChatSessionListResponse(
            sessions=sessions,
            total=total,
            limit=limit,
            offset=offset,
            has_more=has_more,
        )
    except (ChildNotFoundError, UserNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit(settings.chat_rate_limit, key_func=get_chat_rate_limit_key)
async def delete_session(
    request: Request,
    session_id: UUID,
    child_id: UUID,
    access: ChatAccess = Depends(get_chat_access),
    chat_service: ChatService = Depends(get_chat_service),
) -> None:
    ensure_child_id_matches_access(child_id, access)
    try:
        await chat_service.delete_session(session_id, child_id, access)
    except (ChildNotFoundError, ChatSessionNotFoundError, UserNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.patch("/sessions/{session_id}", response_model=ChatSessionResponse)
@limiter.limit(settings.chat_rate_limit, key_func=get_chat_rate_limit_key)
async def update_session(
    request: Request,
    session_id: UUID,
    session_data: ChatSessionUpdate,
    access: ChatAccess = Depends(get_chat_access),
    chat_service: ChatService = Depends(get_chat_service),
) -> ChatSessionResponse:
    try:
        return await chat_service.update_session(session_id, access, session_data)
    except (ChildNotFoundError, ChatSessionNotFoundError, UserNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post("/messages", response_model=ChatResponse)
@limiter.limit(settings.message_rate_limit, key_func=get_chat_rate_limit_key)
async def send_message(
    request: Request,
    body: ChatRequest,
    access: ChatAccess = Depends(get_chat_access),
    chat_service: ChatService = Depends(get_chat_service),
    llm_service: LLMService = Depends(get_llm_service),
) -> ChatResponse:
    ensure_child_id_matches_access(body.child_id, access)
    try:
        reply, session_id, tokens_used, processing_time_ms, metadata = (
            await chat_service.send_message(
                child_id=body.child_id,
                access=access,
                user_message=body.message,
                llm_service=llm_service,
                session_id=body.session_id,
                session_title=body.session_title,
            )
        )
        return ChatResponse(
            reply=reply,
            model_used="gigachat",
            session_id=session_id,
            tokens_used=tokens_used,
            processing_time_ms=processing_time_ms,
            attempts=(metadata or {}).get("attempts"),
            can_skip=(metadata or {}).get("can_skip"),
            task_position=(metadata or {}).get("task_position"),
            tasks_total=(metadata or {}).get("tasks_total"),
        )
    except ProcessingRestrictedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except (
        ChildNotFoundError,
        UserNotFoundError,
        ChatSessionNotFoundError,
        AssignmentNotFoundError,
    ) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process message",
        ) from e


@router.post("/messages/stream")
@limiter.limit(settings.message_rate_limit, key_func=get_chat_rate_limit_key)
async def send_message_stream(
    request: Request,
    body: ChatRequest,
    access: ChatAccess = Depends(get_chat_access),
    chat_service: ChatService = Depends(get_chat_service),
    llm_service: LLMService = Depends(get_llm_service),
) -> StreamingResponse:
    ensure_child_id_matches_access(body.child_id, access)
    try:
        await chat_service._verify_child_access(body.child_id, access)
    except ProcessingRestrictedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except (ChildNotFoundError, UserNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    async def event_generator():
        try:
            async for (
                chunk,
                done,
                session_id,
                tokens_used,
                session_metadata,
            ) in chat_service.stream_message(
                child_id=body.child_id,
                access=access,
                user_message=body.message,
                llm_service=llm_service,
                session_id=body.session_id,
                session_title=body.session_title,
            ):
                if done:
                    metadata = session_metadata or {}
                    payload = StreamChunk(
                        done=True,
                        session_id=session_id,
                        tokens_used=tokens_used,
                        model_used="gigachat",
                        session_title=metadata.get("title"),
                        parent_summary=metadata.get("parent_summary"),
                        safety_notes=metadata.get("safety_notes"),
                        stars_earned=metadata.get("stars_earned"),
                        attempts=metadata.get("attempts"),
                        can_skip=metadata.get("can_skip"),
                        task_position=metadata.get("task_position"),
                        tasks_total=metadata.get("tasks_total"),
                    )
                else:
                    payload = StreamChunk(content=chunk, done=False, session_id=session_id)
                yield f"data: {payload.model_dump_json()}\n\n"
        except ProcessingRestrictedError as e:
            payload = StreamChunk(done=True, error=str(e))
            yield f"data: {payload.model_dump_json()}\n\n"
        except (ChildNotFoundError, UserNotFoundError, ChatSessionNotFoundError, AssignmentNotFoundError) as e:
            payload = StreamChunk(done=True, error=str(e))
            yield f"data: {payload.model_dump_json()}\n\n"
        except DatabaseError:
            payload = StreamChunk(done=True, error="Failed to process message")
            yield f"data: {payload.model_dump_json()}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get(
    "/assignments/{session_id}/progress",
    response_model=AssignmentProgressResponse,
)
@limiter.limit(settings.chat_rate_limit, key_func=get_chat_rate_limit_key)
async def get_assignment_progress(
    request: Request,
    session_id: UUID,
    child_id: UUID,
    access: ChatAccess = Depends(get_chat_access),
    chat_service: ChatService = Depends(get_chat_service),
) -> AssignmentProgressResponse:
    ensure_child_id_matches_access(child_id, access)
    try:
        return await chat_service.get_assignment_progress(child_id, session_id, access)
    except (
        ChildNotFoundError,
        UserNotFoundError,
        AssignmentNotFoundError,
    ) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post(
    "/assignments/{session_id}/skip",
    response_model=AssignmentSkipResponse,
)
@limiter.limit(settings.message_rate_limit, key_func=get_chat_rate_limit_key)
async def skip_assignment_task(
    request: Request,
    session_id: UUID,
    body: AssignmentSkipRequest,
    access: ChatAccess = Depends(get_chat_access),
    chat_service: ChatService = Depends(get_chat_service),
    llm_service: LLMService = Depends(get_llm_service),
) -> AssignmentSkipResponse:
    ensure_child_id_matches_access(body.child_id, access)
    try:
        reply, progress, _ = await chat_service.skip_assignment_task(
            body.child_id, session_id, access, llm_service
        )
        return AssignmentSkipResponse(reply=reply, progress=progress)
    except AssignmentSkipNotAllowedError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except ProcessingRestrictedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except (
        ChildNotFoundError,
        UserNotFoundError,
        AssignmentNotFoundError,
    ) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.get("/messages/{session_id}/{child_id}", response_model=MessageListResponse)
@limiter.limit(settings.chat_rate_limit, key_func=get_chat_rate_limit_key)
async def get_messages(
    request: Request,
    session_id: UUID,
    child_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    before_id: UUID | None = Query(default=None),
    access: ChatAccess = Depends(get_chat_access),
    chat_service: ChatService = Depends(get_chat_service),
) -> MessageListResponse:
    ensure_child_id_matches_access(child_id, access)
    try:
        return await chat_service.get_messages(
            session_id, child_id, access, limit=limit, before_id=before_id
        )
    except (ChildNotFoundError, ChatSessionNotFoundError, UserNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )
