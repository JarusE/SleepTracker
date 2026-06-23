"""create core tables

Revision ID: 0_create_core_tables
Revises: 
Create Date: 2026-02-02

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "0_create_core_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Core auth/user table (without is_admin/language; those come in later migrations)
    op.create_table(
        "user",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("hashed_password", sa.String(), nullable=False),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("verification_token", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.UniqueConstraint("email", name="uq_user_email"),
    )
    op.create_index(op.f("ix_user_email"), "user", ["email"], unique=True)
    op.create_index(op.f("ix_user_verification_token"), "user", ["verification_token"], unique=False)

    # Sleep sessions
    op.create_table(
        "sleepsession",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("start", sa.DateTime(), nullable=False),
        sa.Column("end", sa.DateTime(), nullable=False),
        sa.Column("quality", sa.Integer(), nullable=True),
        sa.Column("notes", sa.String(), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
    )
    op.create_index(op.f("ix_sleepsession_user_id"), "sleepsession", ["user_id"], unique=False)
    op.create_index(op.f("ix_sleepsession_start"), "sleepsession", ["start"], unique=False)

    # Sleep goals
    op.create_table(
        "sleepgoal",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("min_hours", sa.Float(), nullable=False),
        sa.Column("max_hours", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("NOW()")),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
    )
    op.create_index(op.f("ix_sleepgoal_user_id"), "sleepgoal", ["user_id"], unique=False)


def downgrade():
    op.drop_index(op.f("ix_sleepgoal_user_id"), table_name="sleepgoal")
    op.drop_table("sleepgoal")

    op.drop_index(op.f("ix_sleepsession_start"), table_name="sleepsession")
    op.drop_index(op.f("ix_sleepsession_user_id"), table_name="sleepsession")
    op.drop_table("sleepsession")

    op.drop_index(op.f("ix_user_verification_token"), table_name="user")
    op.drop_index(op.f("ix_user_email"), table_name="user")
    op.drop_table("user")

