"""add telegram_bot_sessions for multi-instance bot auth

Revision ID: 7_add_telegram_bot_sessions
Revises: 6_add_bot_link_codes
Create Date: 2026-06-01

"""
from alembic import op
import sqlalchemy as sa


revision = "7_add_telegram_bot_sessions"
down_revision = "6_add_bot_link_codes"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "telegram_bot_sessions",
        sa.Column("telegram_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
        sa.PrimaryKeyConstraint("telegram_id"),
    )
    op.create_index(
        op.f("ix_telegram_bot_sessions_user_id"),
        "telegram_bot_sessions",
        ["user_id"],
        unique=False,
    )


def downgrade():
    op.drop_index(
        op.f("ix_telegram_bot_sessions_user_id"), table_name="telegram_bot_sessions"
    )
    op.drop_table("telegram_bot_sessions")
