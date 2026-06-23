"""add telegram_id to user

Revision ID: 5_add_telegram_id
Revises: 4_add_audit_logs
Create Date: 2026-04-30

"""
from alembic import op
import sqlalchemy as sa


revision = "5_add_telegram_id"
down_revision = "4_add_audit_logs"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("user", sa.Column("telegram_id", sa.Integer(), nullable=True))
    op.create_index(op.f("ix_user_telegram_id"), "user", ["telegram_id"], unique=True)


def downgrade():
    op.drop_index(op.f("ix_user_telegram_id"), table_name="user")
    op.drop_column("user", "telegram_id")
