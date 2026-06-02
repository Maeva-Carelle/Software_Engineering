import pytest
from decimal import Decimal

import app.api.v1.endpoints.beverage.crud as beverage_crud
from app.api.v1.endpoints.beverage.schemas import BeverageCreateSchema
from app.database.connection import SessionLocal

@pytest.fixture(scope='module')
def db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def test_beverage_create_read_delete(db):
    new_beverage_name = 'test-cola'
    new_beverage_price = Decimal('2.50')
    new_beverage_description = 'Kalt'
    new_beverage_stock = 100

    number_of_beverages_before = len(beverage_crud.get_all_beverages(db))

    # Arrange: Instantiate a new beverage object
    beverage = BeverageCreateSchema(
        name=new_beverage_name,
        price=new_beverage_price,
        description=new_beverage_description,
        stock=new_beverage_stock
    )

    # Act: Add beverage to database
    db_beverage = beverage_crud.create_beverage(beverage, db)
    created_beverage_id = db_beverage.id

    # Assert: One more beverage in database
    beverages = beverage_crud.get_all_beverages(db)
    assert len(beverages) == number_of_beverages_before + 1

    # Act: Re-read beverage from database
    read_beverage = beverage_crud.get_beverage_by_id(created_beverage_id, db)

    # Assert: Correct beverage was stored in database
    assert read_beverage.id == created_beverage_id
    assert read_beverage.name == new_beverage_name
    assert read_beverage.price == new_beverage_price

    # Act: Delete beverage
    beverage_crud.delete_beverage_by_id(created_beverage_id, db)

    # Assert: Correct number of beverages in database after deletion
    beverages = beverage_crud.get_all_beverages(db)
    assert len(beverages) == number_of_beverages_before

    # Assert: Correct beverage was deleted from database
    deleted_beverage = beverage_crud.get_beverage_by_id(created_beverage_id, db)
    assert deleted_beverage is None

def test_beverage_update(db):
    # Arrange: create a beverage
    updated_stock = 30
    beverage = BeverageCreateSchema(
        name='test-fanta',
        price=1.50,
        description='Orange',
        stock=20
    )
    db_beverage = beverage_crud.create_beverage(beverage, db)

    # Act: update the beverage
    updated_schema = BeverageCreateSchema(
        name='test-fanta-updated',
        price=2.00,
        description='Orange updated',
        stock=updated_stock
    )
    updated_beverage = beverage_crud.update_beverage(db_beverage, updated_schema, db)

    # Assert: values were updated
    assert updated_beverage.name == 'test-fanta-updated'
    assert updated_beverage.price == Decimal('2.00')
    assert updated_beverage.stock == updated_stock

    # Cleanup
    beverage_crud.delete_beverage_by_id(updated_beverage.id, db)

def test_beverage_get_by_name(db):
    # Arrange: create a beverage
    beverage = BeverageCreateSchema(
        name='test-sprite',
        price=Decimal('1.80'),
        description='Zitrone',
        stock=15
    )
    db_beverage = beverage_crud.create_beverage(beverage, db)

    # Act: get beverage by name
    found_beverage = beverage_crud.get_beverage_by_name('test-sprite', db)

    # Assert: correct beverage was found
    assert found_beverage is not None
    assert found_beverage.id == db_beverage.id
    assert found_beverage.name == 'test-sprite'

    # Cleanup
    beverage_crud.delete_beverage_by_id(db_beverage.id, db)