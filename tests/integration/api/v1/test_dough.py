from decimal import Decimal

import pytest

import app.api.v1.endpoints.dough.crud as dough_crud
from app.api.v1.endpoints.dough.schemas import DoughCreateSchema
from app.database.connection import SessionLocal


@pytest.fixture(scope='module')
def db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_dough_create_read_delete(db):
    # Arrange
    dough_name = 'test_dough'
    number_of_doughs_before = len(dough_crud.get_all_doughs(db))

    dough = DoughCreateSchema(
        name=dough_name,
        price=Decimal('1.11'),
        description='test dough',
        stock=10,
    )

    # Act - Create
    db_dough = dough_crud.create_dough(dough, db)
    created_dough_id = db_dough.id

    # Assert - created
    doughs = dough_crud.get_all_doughs(db)
    assert len(doughs) == number_of_doughs_before + 1

    # Act - Read
    read_dough = dough_crud.get_dough_by_id(created_dough_id, db)

    # Assert
    expected_stock=10
    assert read_dough.id == created_dough_id
    assert read_dough.name == dough_name
    assert read_dough.price == Decimal('1.11')
    assert read_dough.stock == expected_stock

    # Act - Delete
    dough_crud.delete_dough_by_id(created_dough_id, db)

    # Assert - deleted
    doughs = dough_crud.get_all_doughs(db)
    assert len(doughs) == number_of_doughs_before

    deleted_dough = dough_crud.get_dough_by_id(created_dough_id, db)
    assert deleted_dough is None