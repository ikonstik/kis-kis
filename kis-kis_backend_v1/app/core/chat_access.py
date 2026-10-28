from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class ChatAccess:

    parent_id: UUID | None = None
    scoped_child_id: UUID | None = None
    child_token_version: int | None = None

    @property
    def is_child_session(self) -> bool:
        return self.scoped_child_id is not None
