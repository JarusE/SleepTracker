"""add language field

Revision ID: 3_add_language_field
Revises: 2_add_admin_field
Create Date: 2025-01-28 13:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '3_add_language_field'
down_revision = '2_add_admin_field'
branch_labels = None
depends_on = None


def upgrade():
    # Add language field to user table
    op.add_column('user', sa.Column('language', sa.String(), nullable=False, server_default='uk'))
    op.create_index(op.f('ix_user_language'), 'user', ['language'], unique=False)


def downgrade():
    op.drop_index(op.f('ix_user_language'), table_name='user')
    op.drop_column('user', 'language')
