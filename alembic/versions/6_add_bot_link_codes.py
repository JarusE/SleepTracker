"""add bot_link_codes table for Telegram pairing

Revision ID: 6_add_bot_link_codes
Revises: 5_add_telegram_id
Create Date: 2026-06-01

"""
from alembic import op
import sqlalchemy as sa


revision = "6_add_bot_link_codes"
down_revision = "5_add_telegram_id"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "bot_link_codes",
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
        sa.PrimaryKeyConstraint("code"),
    )
    op.create_index(
        op.f("ix_bot_link_codes_user_id"), "bot_link_codes", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_bot_link_codes_expires_at"),
        "bot_link_codes",
        ["expires_at"],
        unique=False,
    )


def downgrade():
    op.drop_index(op.f("ix_bot_link_codes_expires_at"), table_name="bot_link_codes")
    op.drop_index(op.f("ix_bot_link_codes_user_id"), table_name="bot_link_codes")
    op.drop_table("bot_link_codes")
