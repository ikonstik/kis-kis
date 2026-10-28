from uuid import uuid4

import pytest

from app.core.chat_access import ChatAccess
from app.core.exceptions import ChildNotFoundError
from app.repositories.child_repo import ChildRepository
from app.repositories.user_repo import UserRepository
from app.schemas.child import ChildCreate
from app.services.chat import ChatService
from app.services.child_token import get_child_token_service
from app.services.parent import ParentService

pytestmark = pytest.mark.db


@pytest.mark.asyncio
async def test_issue_child_token_and_verify_claims(db_session):
    user_repo = UserRepository(db_session)
    parent = await user_repo.create(
        {
            "email": f"p-{uuid4()}@test.local",
            "password_hash": "hashed-password",
            "legal_rep_consent": True,
        }
    )
    await db_session.commit()

    parent_service = ParentService(db_session)
    child = await parent_service.create_child(
        parent.id,
        ChildCreate(name="Маша", grade=3, avatar_type="fox", legal_rep_consent=True),
    )

    token_response = await parent_service.issue_child_token(
        parent.id, child.id
    )

    claims = get_child_token_service().decode_token(token_response.access_token)
    assert claims.child_id == child.id
    assert claims.parent_id == parent.id
    assert claims.token_version == 0


@pytest.mark.asyncio
async def test_child_token_allows_chat_access_for_scoped_child(db_session):
    user_repo = UserRepository(db_session)
    parent = await user_repo.create(
        {
            "email": f"p-{uuid4()}@test.local",
            "password_hash": "hashed-password",
        }
    )
    await db_session.commit()

    child_repo = ChildRepository(db_session)
    child = await child_repo.create(
        {
            "parent_id": parent.id,
            "name": "Петя",
            "grade": 4,
            "avatar_type": "bear",
        }
    )
    await db_session.commit()

    chat_service = ChatService(db_session)
    await chat_service._verify_child_access(
        child.id,
        ChatAccess(
            scoped_child_id=child.id,
            child_token_version=child.token_version,
        ),
    )


@pytest.mark.asyncio
async def test_child_token_rejects_other_child_id(db_session):
    user_repo = UserRepository(db_session)
    parent = await user_repo.create(
        {
            "email": f"p-{uuid4()}@test.local",
            "password_hash": "hashed-password",
        }
    )
    await db_session.commit()

    child_repo = ChildRepository(db_session)
    child = await child_repo.create(
        {
            "parent_id": parent.id,
            "name": "Саша",
            "grade": 2,
            "avatar_type": "owl",
        }
    )
    other_child_id = uuid4()
    await db_session.commit()

    chat_service = ChatService(db_session)
    with pytest.raises(ChildNotFoundError):
        await chat_service._verify_child_access(
            other_child_id,
            ChatAccess(scoped_child_id=child.id),
        )
