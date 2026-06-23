"""add admin field

Revision ID: 2_add_admin_field
Revises: 08e5b19be524
Create Date: 2025-01-28 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2_add_admin_field'
down_revision = '08e5b19be524'
branch_labels = None
depends_on = None


def upgrade():
    # Add is_admin field to user table
    op.add_column('user', sa.Column('is_admin', sa.Boolean(), nullable=False, server_default='false'))
    op.create_index(op.f('ix_user_is_admin'), 'user', ['is_admin'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_user_is_admin'), table_name='user')
    op.drop_column('user', 'is_admin')
