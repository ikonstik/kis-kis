"""assignment instructions and attempts

Revision ID: 20260926_assignment_progress
Revises: 20260926_assignments_stars
Create Date: 2026-09-26 19:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260926_assignment_progress"
down_revision: Union[str, Sequence[str], None] = "20260926_assignments_stars"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "assignments",
        sa.Column("parent_instructions", sa.Text(), nullable=True),
    )
    op.add_column(
        "assignment_tasks",
        sa.Column("attempts", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("assignment_tasks", "attempts")
    op.drop_column("assignments", "parent_instructions")
