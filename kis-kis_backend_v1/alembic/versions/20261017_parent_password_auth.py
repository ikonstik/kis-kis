"""replace firebase uid with local password hash

Revision ID: 20261017_parent_password
Revises: 20260928_safety_profiles
Create Date: 2026-10-17 12:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261017_parent_password"
down_revision: Union[str, Sequence[str], None] = "20260928_safety_profiles"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("password_hash", sa.String(length=255), nullable=True))
    op.execute("UPDATE users SET password_hash = '' WHERE password_hash IS NULL")
    op.alter_column("users", "password_hash", nullable=False)
    op.drop_index(op.f("ix_users_firebase_uid"), table_name="users")
    op.drop_column("users", "firebase_uid")


def downgrade() -> None:
    op.add_column(
        "users",
        sa.Column("firebase_uid", sa.String(length=128), nullable=True),
    )
    op.execute(
        "UPDATE users SET firebase_uid = 'legacy-' || id::text WHERE firebase_uid IS NULL"
    )
    op.alter_column("users", "firebase_uid", nullable=False)
    op.create_index(op.f("ix_users_firebase_uid"), "users", ["firebase_uid"], unique=True)
    op.drop_column("users", "password_hash")
