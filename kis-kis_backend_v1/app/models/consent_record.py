from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.datetime_utils import utc_now
from app.database import Base


class ConsentRecord(Base):
    __tablename__ = "consent_records"
    __table_args__ = (
        Index(
            "uq_consent_records_user_type",
            "user_id",
            "consent_type",
            unique=True,
            postgresql_where=text("child_id IS NULL"),
        ),
        Index(
            "uq_consent_records_child_type",
            "child_id",
            "consent_type",
            unique=True,
            postgresql_where=text("child_id IS NOT NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    child_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("children.id", ondelete="CASCADE"), nullable=True, index=True
    )
    consent_type: Mapped[str] = mapped_column(String(32), nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    decided_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
    granted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    withdrawn_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    text_version: Mapped[str] = mapped_column(String(32), nullable=False)
    text_title: Mapped[str] = mapped_column(String(255), nullable=False)
    text_body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
