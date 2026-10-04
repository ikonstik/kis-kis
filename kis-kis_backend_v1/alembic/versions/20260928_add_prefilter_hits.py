"""add prefilter hits

Revision ID: 20260928_prefilter_hits
Revises: 20260926_assignment_progress
Create Date: 2026-09-28 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260928_prefilter_hits"
down_revision: Union[str, Sequence[str], None] = "20260926_assignment_progress"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "prefilter_hits",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("child_id", sa.Uuid(), nullable=False),
        sa.Column("parent_id", sa.Uuid(), nullable=False),
        sa.Column("user_message", sa.Text(), nullable=False),
        sa.Column("matched_category", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["parent_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_prefilter_hits_child_id"),
        "prefilter_hits",
        ["child_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_prefilter_hits_parent_id"),
        "prefilter_hits",
        ["parent_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_prefilter_hits_parent_id"), table_name="prefilter_hits")
    op.drop_index(op.f("ix_prefilter_hits_child_id"), table_name="prefilter_hits")
    op.drop_table("prefilter_hits")
