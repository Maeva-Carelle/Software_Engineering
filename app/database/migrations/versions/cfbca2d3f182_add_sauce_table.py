"""add sauce table

Revision ID: cfbca2d3f182
Revises: 096fdd0e24d6
Create Date: 2026-06-30 15:19:46.612447

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'cfbca2d3f182'
down_revision = '096fdd0e24d6'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'sauce',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('price', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('description', sa.String(), nullable=False),
        sa.Column('stock', sa.Integer(), nullable=False),
        sa.Column('spice_level', sa.Enum('MILD', 'MEDIUM', 'HOT', name='spicelevel'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
    )


def downgrade():
    op.drop_table('sauce')
    op.execute("DROP TYPE IF EXISTS spicelevel")
