from datetime import datetime
from uuid import UUID, uuid4
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.core.datetime_utils import utc_now

if TYPE_CHECKING:
    from app.models.child import Child
    from app.models.chat_session import ChatSession


class Assignment(Base):
    __tablename__ = "assignments"
    __table_args__ = (UniqueConstraint("chat_session_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    child_id: Mapped[UUID] = mapped_column(
        ForeignKey("children.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_session_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("chat_sessions.id", ondelete="SET NULL"), nullable=True
    )
    chat_session_id: Mapped[UUID] = mapped_column(
        ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    parent_instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open")
    stars_awarded: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    child: Mapped["Child"] = relationship("Child", back_populates="assignments")
    source_session: Mapped[Optional["ChatSession"]] = relationship(
        "ChatSession",
        foreign_keys=[source_session_id],
    )
    chat_session: Mapped["ChatSession"] = relationship(
        "ChatSession",
        foreign_keys=[chat_session_id],
        back_populates="assignment",
    )
    tasks: Mapped[List["AssignmentTask"]] = relationship(
        "AssignmentTask",
        back_populates="assignment",
        cascade="all, delete-orphan",
        order_by="AssignmentTask.position",
    )


class AssignmentTask(Base):
    __tablename__ = "assignment_tasks"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    assignment_id: Mapped[UUID] = mapped_column(
        ForeignKey("assignments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    check_rubric: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=text("0")
    )
    child_answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    stars: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    answered_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    assignment: Mapped["Assignment"] = relationship(
        "Assignment", back_populates="tasks"
    )
