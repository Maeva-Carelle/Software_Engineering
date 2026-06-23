import pytest

import app.api.v1.endpoints.order.crud as order_crud
import app.api.v1.endpoints.user.crud as user_crud
import app.api.v1.endpoints.dough.crud as dough_crud
import app.api.v1.endpoints.pizza_type.crud as pizza_type_crud
import app.api.v1.endpoints.beverage.crud as beverage_crud
from app.api.v1.endpoints.order.address.schemas import AddressCreateSchema
from app.api.v1.endpoints.order.schemas import OrderCreateSchema
from app.api.v1.endpoints.order.schemas import OrderBeverageQuantityCreateSchema
from app.api.v1.endpoints.user.schemas import UserCreateSchema
from app.api.v1.endpoints.dough.schemas import DoughCreateSchema
from app.api.v1.endpoints.pizza_type.schemas import PizzaTypeCreateSchema
from app.api.v1.endpoints.beverage.schemas import BeverageCreateSchema
from app.database.models import OrderStatus
from app.database.connection import SessionLocal


@pytest.fixture(scope='module')
def db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_test_order(db):
    user = UserCreateSchema(username='test_user')
    db_user = user_crud.create_user(user, db)

    address = AddressCreateSchema(
        street = 'Schoefferstrasse',
        post_code = '64295',
        house_number = 3,
        country = 'Germany',
        town = 'Darmstadt',
        first_name = 'Test',
        last_name = 'User',
    )

    order = OrderCreateSchema(
        address = address,
        user_id = db_user.id,
    )

    db_order = order_crud.create_order(order, db)

    return db_user, db_order


def test_order_create_read_delete(db):

    number_of_orders_before = len(order_crud.get_all_orders(db))

    # Arrange + Act: create test order
    db_user, db_order = create_test_order(db)
    created_user_id = db_user.id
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

    # Arrange + Act: create test order
    db_user, db_order = create_test_order(db)

    # Act: calculate order price
    price = order_crud.get_price_of_order(db_order.id, db)

    # Assert: empty order has price 0
    assert price == 0

    # Cleanup
    order_crud.delete_order_by_id(db_order.id, db)
    user_crud.delete_user_by_id(db_user.id, db)

def test_get_price_of_order(db):

    # Arrange + Act: create test order
    db_user, db_order = create_test_order(db)

    pizza_price = 15.50
    beverage_price = 4.50
    beverage_quantity = 3
    expected_price = pizza_price + beverage_price * beverage_quantity

    # Arrange: instantiate a new dough object
    dough = DoughCreateSchema(
        name='test-price-dough',
        price=1.00,
        description='Test dough',
        stock=50,
    )

    # Act: add dough to database
    db_dough = dough_crud.create_dough(dough, db)

    # Arrange: instantiate a new pizza type object
    pizza_type = PizzaTypeCreateSchema(
        name='test-preis-pizza-type',
        price=pizza_price,
        description='Test pizza type',
        dough_id=db_dough.id,
    )

    # Act: add pizza type to database
    db_pizza_type = pizza_type_crud.create_pizza_type(pizza_type, db)

    # Act: add pizza to order
    db_pizza = order_crud.add_pizza_to_order(db_order, db_pizza_type, db)

    # Arrange: instantiate a new beverage object
    beverage = BeverageCreateSchema(
        name = 'test-price-beverage',
        price = beverage_price,
        description = 'Test beverage',
        stock = 50,
    )

    # Act: add beverage to database
    db_beverage = beverage_crud.create_beverage(beverage, db)

    # Arrange: instantiate a new beverage quantity object
    beverage_quantity_schema = OrderBeverageQuantityCreateSchema(
        beverage_id=db_beverage.id,
        quantity=beverage_quantity,
    )

    # Act: add beverage to order
    order_crud.create_beverage_quantity(
        db_order,
        beverage_quantity_schema,
        db,
    )

    # Act: calculate price of order
    price = order_crud.get_price_of_order(db_order.id, db)

    # Assert: order price
    assert price == pytest.approx(expected_price)

    # Cleanup
    order_crud.delete_beverage_from_order(db_order.id, db_beverage.id, db)
    order_crud.delete_pizza_from_order(db_order, db_pizza.id, db)
    order_crud.delete_order_by_id(db_order.id, db)
    beverage_crud.delete_beverage_by_id(db_beverage.id, db)
    pizza_type_crud.delete_pizza_type_by_id(db_pizza_type.id, db)
    dough_crud.delete_dough_by_id(db_dough.id, db)
    user_crud.delete_user_by_id(db_user.id, db)

def test_order_update_status(db):

    # Arrange + Act: create test order
    db_user, db_order = create_test_order(db)

    # Act: update order status
    updated_order = order_crud.update_order_status(
        db_order,
        OrderStatus.PREPARING,
        db,
    )

    # Assert: order status was updated
    assert updated_order.order_status == OrderStatus.PREPARING

    read_order = order_crud.get_order_by_id(db_order.id, db)
    assert read_order.order_status == OrderStatus.PREPARING

    # Cleanup
    order_crud.delete_order_by_id(db_order.id, db)
    user_crud.delete_user_by_id(db_user.id, db)

def test_get_orders_by_status(db):
    db_user_1, db_order_1 = create_test_order(db)
    db_user_2, db_order_2 = create_test_order(db)

    order_crud.update_order_status(
        db_order_1,
        OrderStatus.PREPARING,
        db,
    )

    filtered_orders = order_crud.get_all_orders(
        db,
        OrderStatus.PREPARING,
    )

    assert db_order_1.id in [order.id for order in filtered_orders]
    assert db_order_2.id not in [order.id for order in filtered_orders]


    order_crud.delete_order_by_id(db_order_1.id, db)
    order_crud.delete_order_by_id(db_order_2.id, db)
    user_crud.delete_user_by_id(db_user_1.id, db)
    user_crud.delete_user_by_id(db_user_2.id, db)

def test_order_add_read_delete_pizza(db):

    # Arrange + Act: create test order
    db_user, db_order = create_test_order(db)

    # Arrange: Instantiate a new dough object
    dough = DoughCreateSchema(
        name='test-order-dough',
        price=1.00,
        description='Test dough',
        stock=50,
    )

    # Act: Add dough to database
    db_dough = dough_crud.create_dough(dough, db)

    # Arrange: Instantiate a new pizza_type object
    pizza_type = PizzaTypeCreateSchema(
        name='test-order-pizza-type',
        price=10.50,
        description='Test pizza type',
        dough_id=db_dough.id,
    )

    # Act: Add pizza_type to database
    db_pizza_type = pizza_type_crud.create_pizza_type(pizza_type, db)

    # Act: add pizza to order
    db_pizza = order_crud.add_pizza_to_order(db_order, db_pizza_type, db)
    created_pizza_id = db_pizza.id

    # Assert: pizza can be read by id
    read_pizza = order_crud.get_pizza_by_id(created_pizza_id, db)
    assert read_pizza.id == created_pizza_id
    assert read_pizza.pizza_type_id == db_pizza_type.id

    # Assert: pizza is listed for order
    pizzas = order_crud.get_all_pizzas_of_order(db_order, db)
    assert len(pizzas) == 1
    assert pizzas[0].id == created_pizza_id

    # Act: delete pizza from order
    deleted = order_crud.delete_pizza_from_order(db_order, created_pizza_id, db)

    # Assert: pizza was deleted
    assert deleted is True

    # Cleanup
    if created_pizza_id is not None:
        order_crud.delete_pizza_from_order(db_order, created_pizza_id, db)

    order_crud.delete_order_by_id(db_order.id, db)
    pizza_type_crud.delete_pizza_type_by_id(db_pizza_type.id, db)
    dough_crud.delete_dough_by_id(db_dough.id, db)
    user_crud.delete_user_by_id(db_user.id, db)


def test_order_add_update_delete_beverage(db):

    # Arrange + Act: create test order
    db_user, db_order = create_test_order(db)

    # Arrange: Instantiate a new beverage object
    beverage = BeverageCreateSchema(
        name='test-order-beverage',
        price= 2.50,
        description='Test beverage',
        stock=50,
    )

    # Act: Add beverage to database
    db_beverage = beverage_crud.create_beverage(beverage, db)

    # Arrange: Instantiate a new beverage quantity object
    beverage_quantity = OrderBeverageQuantityCreateSchema(
        beverage_id= db_beverage.id,
        quantity=2,
    )

    # Act: add beverage to order
    order_crud.create_beverage_quantity(
        db_order,
        beverage_quantity,
        db,
    )

    # Assert: beverage quantity can be read
    read_beverage_quantity = order_crud.get_beverage_quantity_by_id(
        db_order.id,
        db_beverage.id,
        db,
    )

    new_quantity = 2
    assert read_beverage_quantity.quantity == new_quantity

    # Assert: beverage is listed for order
    beverages = order_crud.get_joined_beverage_quantities_by_order(db_order.id, db)
    assert len(beverages) == 1

    # Act: update beverage quantity
    updated_beverage_quantity = order_crud.update_beverage_quantity_of_order(
        db_order.id,
        db_beverage.id,
        4,
        db,
    )

    new_updated_quantity = 4

    # Assert: beverage quantity updated
    assert updated_beverage_quantity.quantity == new_updated_quantity

    # Act: delete beverage from order
    deleted = order_crud.delete_beverage_from_order(
        db_order.id,
        db_beverage.id,
        db,
    )

    # Assert: beverage deleted from order
    assert deleted is True
    deleted_beverage_quantity = order_crud.get_beverage_quantity_by_id(
        db_order.id,
        db_beverage.id,
        db,
    )
    assert deleted_beverage_quantity is None

    order_crud.delete_beverage_from_order(db_order.id, db_beverage.id, db)
    order_crud.delete_order_by_id(db_order.id, db)
    beverage_crud.delete_beverage_by_id(db_beverage.id, db)
    user_crud.delete_user_by_id(db_user.id, db)