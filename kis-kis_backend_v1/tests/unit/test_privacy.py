import pytest
from pydantic import ValidationError

from app.core.exceptions import ConsentRequiredError, ProcessingRestrictedError
from app.core.privacy import (
    JOURNAL_FRAGMENT_LIMIT,
    ensure_legal_rep_consent,
    ensure_parent_consent,
    ensure_processing_allowed,
    ensure_stored_legal_rep_consent,
    journal_fragment,
)
from app.schemas.auth import ParentRegisterRequest

pytestmark = pytest.mark.unit


def test_journal_fragment_truncates_long_text():
    text = "а" * 200
    fragment = journal_fragment(text)
    assert len(fragment) == JOURNAL_FRAGMENT_LIMIT
    assert fragment == text[:JOURNAL_FRAGMENT_LIMIT]


def test_journal_fragment_keeps_short_text():
    assert journal_fragment("  короткий вопрос  ") == "короткий вопрос"


def test_parent_consent_required():
    with pytest.raises(ConsentRequiredError):
        ensure_parent_consent(False)
    ensure_parent_consent(True)


def test_legal_rep_consent_required():
    with pytest.raises(ConsentRequiredError):
        ensure_legal_rep_consent(False)
    ensure_legal_rep_consent(True)


def test_stored_legal_rep_consent_required():
    with pytest.raises(ConsentRequiredError):
        ensure_stored_legal_rep_consent(type("User", (), {"legal_rep_consent": False})())
    ensure_stored_legal_rep_consent(type("User", (), {"legal_rep_consent": True})())


def test_processing_restricted_blocks_service():
    with pytest.raises(ProcessingRestrictedError):
        ensure_processing_allowed(type("User", (), {"processing_restricted": True})())


def test_register_requires_parent_consent():
    with pytest.raises(ValidationError):
        ParentRegisterRequest(
            email="parent@example.com",
            password="secret12",
            parent_consent=False,
            legal_rep_consent=True,
        )
    schema = ParentRegisterRequest(
        email="parent@example.com",
        password="secret12",
        parent_consent=True,
        legal_rep_consent=True,
        journal_consent=False,
    )
    assert schema.parent_consent is True
    assert schema.legal_rep_consent is True
    assert schema.journal_consent is False


def test_register_requires_legal_rep_consent():
    with pytest.raises(ValidationError):
        ParentRegisterRequest(
            email="parent@example.com",
            password="secret12",
            parent_consent=True,
            legal_rep_consent=False,
        )
