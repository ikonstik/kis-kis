"""add_child_token_version

Revision ID: 20260926_child_token_version
Revises: 20260704_parent_controls
Create Date: 2026-09-26 17:08:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260926_child_token_version"
down_revision: Union[str, Sequence[str], None] = "20260704_parent_controls"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "children",
        sa.Column(
            "token_version",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )
    op.alter_column("children", "token_version", server_default=None)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("children", "token_version")
