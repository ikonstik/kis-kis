from datetime import datetime
from uuid import uuid4, UUID
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.datetime_utils import utc_now
from app.database import Base

if TYPE_CHECKING:
    from app.models.assignment import Assignment
    from app.models.chat_session import ChatSession
    from app.models.user import User


class Child(Base):
    __tablename__ = "children"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    parent_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    avatar_type: Mapped[str] = mapped_column(String(50), default="fox")
    grade: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    teaching_profile: Mapped[str] = mapped_column(
        String(20), nullable=False, default="mentor"
    )
    safety_level: Mapped[str] = mapped_column(
        String(20), nullable=False, default="standard"
    )
    custom_instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    legal_rep_consent: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    legal_rep_consent_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    journal_consent: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    journal_consent_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stars_earned: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    parent: Mapped["User"] = relationship("User", back_populates="children")
    chat_sessions: Mapped[List["ChatSession"]] = relationship(
        "ChatSession", back_populates="child", cascade="all, delete-orphan"
    )
    assignments: Mapped[List["Assignment"]] = relationship(
        "Assignment", back_populates="child", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Child(id={self.id}, name={self.name}, grade={self.grade}, avatar={self.avatar_type})>"
