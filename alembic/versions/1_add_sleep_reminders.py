from alembic import op
import sqlalchemy as sa

revision = "1_add_sleep_reminders"
down_revision = "0_create_core_tables"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "sleep_reminders",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("user.id"), nullable=False, index=True),
        sa.Column("time_local", sa.Time, nullable=False),
        sa.Column("tz", sa.String(length=64), nullable=False, server_default="Europe/Kyiv"),
        sa.Column("enabled", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column("last_sent_date", sa.Date, nullable=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime, nullable=False, server_default=sa.text("NOW()")),
    )

def downgrade():
    op.drop_table("sleep_reminders")