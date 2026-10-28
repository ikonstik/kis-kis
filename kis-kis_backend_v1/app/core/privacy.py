from datetime import timedelta

from app.core.datetime_utils import utc_now
from app.core.exceptions import ConsentRequiredError, ProcessingRestrictedError

JOURNAL_FRAGMENT_LIMIT = 120
JOURNAL_RETENTION_DAYS = 30
PROCESSING_RESTRICTED_MESSAGE = (
    "Обработка персональных данных ограничена. "
    "Снимите ограничение в кабинете родителя."
)


def journal_fragment(text: str) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) <= JOURNAL_FRAGMENT_LIMIT:
        return cleaned
    return cleaned[:JOURNAL_FRAGMENT_LIMIT]


def journal_retention_cutoff():
    return utc_now() - timedelta(days=JOURNAL_RETENTION_DAYS)


def ensure_parent_consent(accepted: bool) -> None:
    if not accepted:
        raise ConsentRequiredError(
            "Необходимо согласие на обработку персональных данных"
        )


def ensure_legal_rep_consent(accepted: bool) -> None:
    if not accepted:
        raise ConsentRequiredError(
            "Необходимо согласие законного представителя на обработку "
            "персональных данных ребёнка"
        )


def ensure_stored_legal_rep_consent(user) -> None:
    ensure_legal_rep_consent(getattr(user, "legal_rep_consent", False) is True)


def ensure_processing_allowed(user) -> None:
    if getattr(user, "processing_restricted", False) is True:
        raise ProcessingRestrictedError(PROCESSING_RESTRICTED_MESSAGE)
