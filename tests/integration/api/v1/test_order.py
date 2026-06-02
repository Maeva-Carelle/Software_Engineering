import pytest

import app.api.v1.endpoints.order.crud as order_crud
import app.api.v1.endpoints.user.crud as user_crud
from app.api.v1.endpoints.order.address.schemas import AddressCreateSchema
from app.api.v1.endpoints.order.schemas import OrderCreateSchema
from app.api.v1.endpoints.user.schemas import UserCreateSchema

from app.database.connection import SessionLocal


@pytest.fixture(scope='module')
def db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_order_create_read_delete(db):
    new_user_name = 'test_order_user'
    number_of_orders_before = len(order_crud.get_all_orders(db))

    # Arrange: Instantiate a new user object
    user = UserCreateSchema(username=new_user_name)

    # Act: Add user to database
    db_user = user_crud.create_user(user, db)
    created_user_id = db_user.id

    # Arrange: Instantiate a new address object for the order
    address = AddressCreateSchema(
        street='Schoefferstrasse',
        post_code='64295',
        house_number=3,
        country='Germany',
        town='Darmstadt',
        first_name='Test',
        last_name='User',
    )

    # Arrange: create order object
    order = OrderCreateSchema(
        address=address,
        user_id=created_user_id,
    )

    # Act: add order to database
    db_order = order_crud.create_order(order, db)
    created_order_id = db_order.id

    # Assert: one more order in database
    orders = order_crud.get_all_orders(db)
    assert len(orders) == number_of_orders_before + 1

    # Act: re-read order from database
    read_order = order_crud.get_order_by_id(created_order_id, db)

    # Assert: correct order was stored
    assert read_order.id == created_order_id
    assert read_order.user_id == created_user_id

    # Act: delete order
    order_crud.delete_order_by_id(created_order_id, db)

    # Assert: correct number of orders in database after deletion
    orders = order_crud.get_all_orders(db)
    assert len(orders) == number_of_orders_before

    # Assert: correct order was deleted from database
    deleted_order = order_crud.get_order_by_id(created_order_id, db)
    assert deleted_order is None

    # Cleanup: delete test user
    user_crud.delete_user_by_id(created_user_id, db)

def test_get_price_of_empty_order(db):
        # Arrange: create user
        test_user = UserCreateSchema(username='test_order_user')
        db_user = user_crud.create_user(test_user, db)

        # Arrange: create address
        address = AddressCreateSchema(
            street='Schoefferstrasse',
            post_code='64295',
            house_number=3,
            country='Germany',
            town='Darmstadt',
            first_name='Test',
            last_name='User',
        )

        # Arrange: create empty order
        order = OrderCreateSchema(
            address=address,
            user_id=db_user.id,
        )
        db_order = order_crud.create_order(order, db)


        # Act: calculate price of order
        price = order_crud.get_price_of_order(db_order.id, db)

        # Assert: empty order has price 0
        assert price == 0


        # Cleanup
        order_crud.delete_order_by_id(db_order.id, db)
        user_crud.delete_user_by_id(db_user.id, db)