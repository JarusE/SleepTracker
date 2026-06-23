"""add sleep reminders

Revision ID: 08e5b19be524
Revises: 1_add_sleep_reminders
Create Date: 2025-10-27 10:50:08.853433

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '08e5b19be524'
down_revision: Union[str, Sequence[str], None] = '1_add_sleep_reminders'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # NOTE: this revision originally duplicated the table creation from
    # `1_add_sleep_reminders`. It's kept as a no-op to preserve revision history.
    pass

def downgrade() -> None:
    pass
