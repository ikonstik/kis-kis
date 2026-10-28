"""account-level consents and consent_records ledger

Revision ID: 20261017_consent_records
Revises: 20261017_privacy_consents
Create Date: 2026-10-17 18:20:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261017_consent_records"
down_revision: Union[str, Sequence[str], None] = "20261017_privacy_consents"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "parent_consent",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "legal_rep_consent",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "users",
        sa.Column("legal_rep_consent_at", sa.DateTime(), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column(
            "journal_consent",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "users",
        sa.Column("journal_consent_at", sa.DateTime(), nullable=True),
    )
    op.execute(
        "UPDATE users SET parent_consent = true, "
        "legal_rep_consent = true, "
        "legal_rep_consent_at = parent_consent_at"
    )
    op.execute(
        "UPDATE users SET journal_consent = true, "
        "journal_consent_at = ("
        "SELECT MIN(c.journal_consent_at) FROM children c "
        "WHERE c.parent_id = users.id AND c.journal_consent IS TRUE"
        ") "
        "WHERE EXISTS ("
        "SELECT 1 FROM children c "
        "WHERE c.parent_id = users.id AND c.journal_consent IS TRUE"
        ")"
    )

    op.create_table(
        "consent_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("child_id", sa.Uuid(), nullable=True),
        sa.Column("consent_type", sa.String(length=32), nullable=False),
        sa.Column("granted", sa.Boolean(), nullable=False),
        sa.Column("decided_at", sa.DateTime(), nullable=False),
        sa.Column("granted_at", sa.DateTime(), nullable=True),
        sa.Column("withdrawn_at", sa.DateTime(), nullable=True),
        sa.Column("text_version", sa.String(length=32), nullable=False),
        sa.Column("text_title", sa.String(length=255), nullable=False),
        sa.Column("text_body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["child_id"], ["children.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_consent_records_user_id", "consent_records", ["user_id"]
    )
    op.create_index(
        "ix_consent_records_child_id", "consent_records", ["child_id"]
    )
    op.create_index(
        "uq_consent_records_user_type",
        "consent_records",
        ["user_id", "consent_type"],
        unique=True,
        postgresql_where=sa.text("child_id IS NULL"),
    )
    op.create_index(
        "uq_consent_records_child_type",
        "consent_records",
        ["child_id", "consent_type"],
        unique=True,
        postgresql_where=sa.text("child_id IS NOT NULL"),
    )

    op.execute(
        """
        INSERT INTO consent_records (
            id, user_id, child_id, consent_type, granted, decided_at,
            granted_at, withdrawn_at, text_version, text_title, text_body, created_at
        )
        SELECT
            gen_random_uuid(),
            u.id,
            NULL,
            'parent_pd',
            true,
            u.parent_consent_at,
            u.parent_consent_at,
            NULL,
            '2026-10-17',
            'Согласие на обработку персональных данных',
            'Даю согласие на обработку моих персональных данных: адреса электронной '
            'почты, хеша пароля и идентификатора аккаунта. Согласие нужно, чтобы '
            'создать кабинет родителя. Его можно отозвать в разделе «Конфиденциальность»: '
            'тогда аккаунт и связанные данные будут удалены.',
            u.parent_consent_at
        FROM users u
        """
    )
    op.execute(
        """
        INSERT INTO consent_records (
            id, user_id, child_id, consent_type, granted, decided_at,
            granted_at, withdrawn_at, text_version, text_title, text_body, created_at
        )
        SELECT
            gen_random_uuid(),
            u.id,
            NULL,
            'legal_rep',
            u.legal_rep_consent,
            COALESCE(u.legal_rep_consent_at, u.parent_consent_at),
            u.legal_rep_consent_at,
            NULL,
            '2026-10-17',
            'Согласие законного представителя',
            'Как законный представитель даю согласие на обработку персональных данных '
            'ребёнка для образовательной услуги: имя, класс, педагогический профиль, '
            'инструкции родителя и текст диалога.',
            COALESCE(u.legal_rep_consent_at, u.parent_consent_at)
        FROM users u
        """
    )
    op.execute(
        """
        INSERT INTO consent_records (
            id, user_id, child_id, consent_type, granted, decided_at,
            granted_at, withdrawn_at, text_version, text_title, text_body, created_at
        )
        SELECT
            gen_random_uuid(),
            u.id,
            NULL,
            'journal',
            u.journal_consent,
            COALESCE(u.journal_consent_at, u.parent_consent_at),
            u.journal_consent_at,
            NULL,
            '2026-10-17',
            'Согласие на журнал срабатываний фильтра',
            'Отдельное согласие: если фильтр остановит опасный вопрос, родитель может '
            'увидеть время, категорию и фрагмент сообщения (до 120 символов). '
            'Записи хранятся 30 дней.',
            COALESCE(u.journal_consent_at, u.parent_consent_at)
        FROM users u
        """
    )
    op.execute(
        """
        INSERT INTO consent_records (
            id, user_id, child_id, consent_type, granted, decided_at,
            granted_at, withdrawn_at, text_version, text_title, text_body, created_at
        )
        SELECT
            gen_random_uuid(),
            c.parent_id,
            c.id,
            'legal_rep',
            c.legal_rep_consent,
            c.legal_rep_consent_at,
            c.legal_rep_consent_at,
            NULL,
            '2026-10-17',
            'Согласие законного представителя',
            'Как законный представитель даю согласие на обработку персональных данных '
            'ребёнка для образовательной услуги: имя, класс, педагогический профиль, '
            'инструкции родителя и текст диалога.',
            c.legal_rep_consent_at
        FROM children c
        """
    )
    op.execute(
        """
        INSERT INTO consent_records (
            id, user_id, child_id, consent_type, granted, decided_at,
            granted_at, withdrawn_at, text_version, text_title, text_body, created_at
        )
        SELECT
            gen_random_uuid(),
            c.parent_id,
            c.id,
            'journal',
            c.journal_consent,
            COALESCE(c.journal_consent_at, c.created_at),
            c.journal_consent_at,
            NULL,
            '2026-10-17',
            'Согласие на журнал срабатываний фильтра',
            'Отдельное согласие: если фильтр остановит опасный вопрос, родитель может '
            'увидеть время, категорию и фрагмент сообщения (до 120 символов). '
            'Записи хранятся 30 дней.',
            COALESCE(c.journal_consent_at, c.created_at)
        FROM children c
        """
    )


def downgrade() -> None:
    op.drop_index("uq_consent_records_child_type", table_name="consent_records")
    op.drop_index("uq_consent_records_user_type", table_name="consent_records")
    op.drop_index("ix_consent_records_child_id", table_name="consent_records")
    op.drop_index("ix_consent_records_user_id", table_name="consent_records")
    op.drop_table("consent_records")
    op.drop_column("users", "journal_consent_at")
    op.drop_column("users", "journal_consent")
    op.drop_column("users", "legal_rep_consent_at")
    op.drop_column("users", "legal_rep_consent")
    op.drop_column("users", "parent_consent")
