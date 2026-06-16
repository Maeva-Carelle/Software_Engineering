"""remove length limit for description of pizza type

Revision ID: 096fdd0e24d6
Revises: 40ae859bce90
Create Date: 2026-06-16 10:34:00.622081

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '096fdd0e24d6'
down_revision = '40ae859bce90'
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column(
        'pizza_type',
        'description',
        existing_type=sa.String(length=30),
        type_=sa.String(),
        existing_nullable=False,
    )

def downgrade():
    op.alter_column(
        'pizza_type',
        'description',
        existing_type=sa.String(),
        type_=sa.String(length=30),
        existing_nullable=False,
    )