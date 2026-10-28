from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from uuid import UUID
from app.api.dependencies import (
    get_assignment_service,
    get_current_user_id,
    get_parent_service,
)
from app.config import settings
from app.core.rate_limit import get_parent_user_key, limiter
from app.schemas.child import ChildCreate, ChildUpdate, ChildResponse, ChildListResponse
from app.schemas.child_token import ChildTokenResponse
from app.services.parent import ParentService
from app.core.exceptions import (
    UserNotFoundError,
    ChildNotFoundError,
    DuplicateChildError,
    ChatSessionNotFoundError,
    DatabaseError,
    ConsentRequiredError,
    ProcessingRestrictedError,
)
from app.schemas.assignment import (
    AssignmentCreateRequest,
    AssignmentListResponse,
    AssignmentResponse,
    AssignmentSuggestRequest,
    AssignmentSuggestResponse,
)
from app.services.assignment import AssignmentService
from app.services.llm.service import LLMService, get_llm_service
from app.schemas.safety import SafetyEventListResponse

router = APIRouter(prefix="/parents", tags=["Parents"])


@router.post(
    "/children", response_model=ChildResponse, status_code=status.HTTP_201_CREATED
)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def create_child(
    request: Request,
    child_data: ChildCreate,
    parent_id: UUID = Depends(get_current_user_id),
    parent_service: ParentService = Depends(get_parent_service),
) -> ChildResponse:
    try:
        child = await parent_service.create_child(parent_id, child_data)
        return child
    except DuplicateChildError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except ConsentRequiredError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ProcessingRestrictedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except UserNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.get("/children", response_model=ChildListResponse)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def get_children(
    request: Request,
    parent_id: UUID = Depends(get_current_user_id),
    parent_service: ParentService = Depends(get_parent_service),
) -> ChildListResponse:
    try:
        children = await parent_service.get_children(parent_id)
        return ChildListResponse(children=children, total=len(children))
    except UserNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.get("/children/{child_id}", response_model=ChildResponse)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def get_child(
    request: Request,
    child_id: UUID,
    parent_id: UUID = Depends(get_current_user_id),
    parent_service: ParentService = Depends(get_parent_service),
) -> ChildResponse:
    try:
        child = await parent_service.get_child(parent_id, child_id)
        return child
    except (UserNotFoundError, ChildNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.patch("/children/{child_id}", response_model=ChildResponse)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def update_child(
    request: Request,
    child_id: UUID,
    update_data: ChildUpdate,
    parent_id: UUID = Depends(get_current_user_id),
    parent_service: ParentService = Depends(get_parent_service),
) -> ChildResponse:
    try:
        child = await parent_service.update_child(parent_id, child_id, update_data)
        return child
    except ChildNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except UserNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post(
    "/children/{child_id}/token",
    response_model=ChildTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def issue_child_token(
    request: Request,
    child_id: UUID,
    parent_id: UUID = Depends(get_current_user_id),
    parent_service: ParentService = Depends(get_parent_service),
) -> ChildTokenResponse:
    try:
        return await parent_service.issue_child_token(parent_id, child_id)
    except ProcessingRestrictedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except (UserNotFoundError, ChildNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post(
    "/children/{child_id}/token/revoke",
    status_code=status.HTTP_204_NO_CONTENT,
)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def revoke_child_tokens(
    request: Request,
    child_id: UUID,
    parent_id: UUID = Depends(get_current_user_id),
    parent_service: ParentService = Depends(get_parent_service),
) -> None:
    try:
        await parent_service.revoke_child_tokens(parent_id, child_id)
    except (UserNotFoundError, ChildNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.delete("/children/{child_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def delete_child(
    request: Request,
    child_id: UUID,
    parent_id: UUID = Depends(get_current_user_id),
    parent_service: ParentService = Depends(get_parent_service),
) -> None:
    try:
        await parent_service.delete_child(parent_id, child_id)
    except ChildNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except UserNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post(
    "/children/{child_id}/assignments/suggest",
    response_model=AssignmentSuggestResponse,
)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def suggest_assignment(
    request: Request,
    child_id: UUID,
    body: AssignmentSuggestRequest,
    parent_id: UUID = Depends(get_current_user_id),
    assignment_service: AssignmentService = Depends(get_assignment_service),
    llm_service: LLMService = Depends(get_llm_service),
) -> AssignmentSuggestResponse:
    try:
        result = await assignment_service.suggest_from_session(
            parent_id,
            child_id,
            body.source_session_id,
            llm_service,
            rejected=[item.model_dump() for item in body.rejected],
            accepted=[item.model_dump() for item in body.accepted],
        )
        return AssignmentSuggestResponse.model_validate(result)
    except ProcessingRestrictedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except (ChildNotFoundError, UserNotFoundError, ChatSessionNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.post(
    "/children/{child_id}/assignments",
    response_model=AssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def create_assignment(
    request: Request,
    child_id: UUID,
    body: AssignmentCreateRequest,
    parent_id: UUID = Depends(get_current_user_id),
    assignment_service: AssignmentService = Depends(get_assignment_service),
) -> AssignmentResponse:
    try:
        return await assignment_service.create_from_session(
            parent_id,
            child_id,
            body.source_session_id,
            tasks=[item.model_dump() for item in body.tasks],
            title=body.title,
        )
    except ProcessingRestrictedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except (ChildNotFoundError, UserNotFoundError, ChatSessionNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.get(
    "/children/{child_id}/assignments",
    response_model=AssignmentListResponse,
)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def list_assignments(
    request: Request,
    child_id: UUID,
    parent_id: UUID = Depends(get_current_user_id),
    assignment_service: AssignmentService = Depends(get_assignment_service),
) -> AssignmentListResponse:
    try:
        return await assignment_service.list_for_child(parent_id, child_id)
    except (ChildNotFoundError, UserNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.get(
    "/children/{child_id}/safety-events",
    response_model=SafetyEventListResponse,
)
@limiter.limit(settings.parent_rate_limit, key_func=get_parent_user_key)
async def list_safety_events(
    request: Request,
    child_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    parent_id: UUID = Depends(get_current_user_id),
    parent_service: ParentService = Depends(get_parent_service),
) -> SafetyEventListResponse:
    try:
        return await parent_service.list_safety_events(
            parent_id,
            child_id,
            limit,
            offset,
        )
    except (ChildNotFoundError, UserNotFoundError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
