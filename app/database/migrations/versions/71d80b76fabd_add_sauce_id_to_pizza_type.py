"""add sauce_id to pizza_type

Revision ID: 71d80b76fabd
Revises: cfbca2d3f182
Create Date: 2026-07-02 17:03:31.348773

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '71d80b76fabd'
down_revision = 'cfbca2d3f182'
branch_labels = None
depends_on = None

DEFAULT_SAUCE_ID = '11111111-1111-1111-1111-111111111111'

sauce_table = sa.table(
    'sauce',
    sa.column('id', sa.Uuid()),
    sa.column('name', sa.String()),
    sa.column('price', sa.Numeric(precision=10, scale=2)),
    sa.column('description', sa.String()),
    sa.column('stock', sa.Integer()),
    sa.column('spice_level', sa.Enum('MILD', 'MEDIUM', 'HOT', name='spicelevel', create_type=False)),
)


def upgrade():
    op.bulk_insert(
        sauce_table,
        [
            {
                'id': DEFAULT_SAUCE_ID,
                'name': 'Tomato',
                'price': 1.00,
                'description': 'Default tomato sauce',
                'stock': 100,
                'spice_level': 'MILD',
            },
        ],
    )

    op.add_column(
        'pizza_type',
        sa.Column('sauce_id', sa.Uuid(), nullable=False, server_default=DEFAULT_SAUCE_ID),
    )
    op.create_foreign_key(
        'fk_pizza_type_sauce_id_sauce',
        'pizza_type', 'sauce',
        ['sauce_id'], ['id'],
    )
    op.alter_column('pizza_type', 'sauce_id', server_default=None)


def downgrade():
    op.drop_constraint('fk_pizza_type_sauce_id_sauce', 'pizza_type', type_='foreignkey')
    op.drop_column('pizza_type', 'sauce_id')
    op.execute(
        sauce_table.delete().where(sauce_table.c.id == DEFAULT_SAUCE_ID)
    )
