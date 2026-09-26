from datetime import datetime
from uuid import uuid4, UUID
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import String, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.assignment import Assignment


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    child_id: Mapped[UUID] = mapped_column(
        ForeignKey("children.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="Новый чат")
    subject: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    parent_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    safety_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    is_active: Mapped[bool] = mapped_column(default=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False, default="chat")

    child: Mapped["Child"] = relationship("Child", back_populates="chat_sessions")
    messages: Mapped[List["Message"]] = relationship(
        "Message", back_populates="chat_session", cascade="all, delete-orphan"
    )
    assignment: Mapped[Optional["Assignment"]] = relationship(
        "Assignment",
        back_populates="chat_session",
        foreign_keys="Assignment.chat_session_id",
        uselist=False,
    )

    def __repr__(self) -> str:
        return (
            f"<ChatSession(id={self.id}, title={self.title}, subject={self.subject})>"
        )
