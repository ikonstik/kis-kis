"""add_parent_controls_and_chat_metadata

Revision ID: 20260704_parent_controls
Revises: 9b79783db388
Create Date: 2026-07-04 15:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260704_parent_controls"
down_revision: Union[str, Sequence[str], None] = "9b79783db388"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "children",
        sa.Column(
            "content_filter_mode",
            sa.String(length=20),
            nullable=False,
            server_default="school",
        ),
    )
    op.add_column(
        "children",
        sa.Column("custom_content_rule", sa.Text(), nullable=True),
    )
    op.add_column(
        "chat_sessions",
        sa.Column("parent_summary", sa.Text(), nullable=True),
    )
    op.add_column(
        "chat_sessions",
        sa.Column("safety_notes", sa.Text(), nullable=True),
    )
    op.alter_column("children", "content_filter_mode", server_default=None)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("chat_sessions", "safety_notes")
    op.drop_column("chat_sessions", "parent_summary")
    op.drop_column("children", "custom_content_rule")
    op.drop_column("children", "content_filter_mode")
