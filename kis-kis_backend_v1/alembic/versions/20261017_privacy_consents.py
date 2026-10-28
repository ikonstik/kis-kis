"""parent consents, processing restriction, journal consent

Revision ID: 20261017_privacy_consents
Revises: 20261017_parent_password
Create Date: 2026-10-17 15:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261017_privacy_consents"
down_revision: Union[str, Sequence[str], None] = "20261017_parent_password"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("parent_consent_at", sa.DateTime(), nullable=True))
    op.execute("UPDATE users SET parent_consent_at = created_at WHERE parent_consent_at IS NULL")
    op.alter_column("users", "parent_consent_at", nullable=False)
    op.add_column(
        "users",
        sa.Column(
            "processing_restricted",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    op.add_column(
        "children",
        sa.Column(
            "legal_rep_consent",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )
    op.add_column(
        "children",
        sa.Column("legal_rep_consent_at", sa.DateTime(), nullable=True),
    )
    op.execute(
        "UPDATE children SET legal_rep_consent_at = created_at "
        "WHERE legal_rep_consent_at IS NULL"
    )
    op.alter_column("children", "legal_rep_consent_at", nullable=False)
    op.add_column(
        "children",
        sa.Column(
            "journal_consent",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "children",
        sa.Column("journal_consent_at", sa.DateTime(), nullable=True),
    )
    op.execute("DELETE FROM prefilter_hits")


def downgrade() -> None:
    op.drop_column("children", "journal_consent_at")
    op.drop_column("children", "journal_consent")
    op.drop_column("children", "legal_rep_consent_at")
    op.drop_column("children", "legal_rep_consent")
    op.drop_column("users", "processing_restricted")
    op.drop_column("users", "parent_consent_at")
