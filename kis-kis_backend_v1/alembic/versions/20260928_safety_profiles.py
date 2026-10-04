"""add safety profiles and enrich safety events

Revision ID: 20260928_safety_profiles
Revises: 20260928_prefilter_hits
Create Date: 2026-09-28 22:50:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260928_safety_profiles"
down_revision: Union[str, Sequence[str], None] = "20260928_prefilter_hits"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "children",
        sa.Column(
            "teaching_profile",
            sa.String(length=20),
            nullable=False,
            server_default="mentor",
        ),
    )
    op.add_column(
        "children",
        sa.Column(
            "safety_level",
            sa.String(length=20),
            nullable=False,
            server_default="standard",
        ),
    )
    op.add_column(
        "children",
        sa.Column("custom_instructions", sa.Text(), nullable=True),
    )
    op.execute(
        """
        UPDATE children
        SET teaching_profile = CASE
            WHEN content_filter_mode = 'none' THEN 'helper'
            ELSE 'mentor'
        END,
        safety_level = 'standard',
        custom_instructions = custom_content_rule
        """
    )
    op.alter_column("children", "teaching_profile", server_default=None)
    op.alter_column("children", "safety_level", server_default=None)
    op.drop_column("children", "custom_content_rule")
    op.drop_column("children", "content_filter_mode")

    op.add_column(
        "prefilter_hits",
        sa.Column(
            "source",
            sa.String(length=20),
            nullable=False,
            server_default="input",
        ),
    )
    op.add_column(
        "prefilter_hits",
        sa.Column(
            "action",
            sa.String(length=30),
            nullable=False,
            server_default="blocked",
        ),
    )
    op.alter_column("prefilter_hits", "source", server_default=None)
    op.alter_column("prefilter_hits", "action", server_default=None)
    op.create_index(
        op.f("ix_prefilter_hits_created_at"),
        "prefilter_hits",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_prefilter_hits_created_at"),
        table_name="prefilter_hits",
    )
    op.drop_column("prefilter_hits", "action")
    op.drop_column("prefilter_hits", "source")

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
    op.execute(
        """
        UPDATE children
        SET content_filter_mode = CASE
            WHEN custom_instructions IS NOT NULL THEN 'custom'
            WHEN teaching_profile = 'helper' THEN 'none'
            ELSE 'school'
        END,
        custom_content_rule = custom_instructions
        """
    )
    op.alter_column("children", "content_filter_mode", server_default=None)
    op.drop_column("children", "custom_instructions")
    op.drop_column("children", "safety_level")
    op.drop_column("children", "teaching_profile")
