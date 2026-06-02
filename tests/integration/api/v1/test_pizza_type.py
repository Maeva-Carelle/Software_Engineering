import pytest

import app.api.v1.endpoints.dough.crud as dough_crud
import app.api.v1.endpoints.pizza_type.crud as pizza_type_crud
from app.api.v1.endpoints.dough.schemas import DoughCreateSchema
from app.api.v1.endpoints.pizza_type.schemas import PizzaTypeCreateSchema
from app.database.connection import SessionLocal

PIZZA_PRICE = 10.5
UPDATED_DOUGH_PRICE = 4.0
UPDATED_DOUGH_STOCK = 20
UPDATED_PIZZA_PRICE = 15.0

@pytest.fixture(scope='module')
def db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_pizza_type_create_read_delete(db):
    dough = DoughCreateSchema(
        name='TestDough',
        price=2.5,
        description='Dough de test',
        stock=10
    )

    created_dough = dough_crud.create_dough(
        dough,
        db
    )

    number_before = len(
        pizza_type_crud.get_all_pizza_types(db)
    )

    pizza_type = PizzaTypeCreateSchema(
        name='TestPizza',
        price=PIZZA_PRICE,
        description='Pizza de test',
        dough_id=created_dough.id
    )

    db_pizza_type = pizza_type_crud.create_pizza_type(
        pizza_type,
        db
    )

    created_pizza_id = db_pizza_type.id

    pizza_types = pizza_type_crud.get_all_pizza_types(db)

    assert len(pizza_types) == number_before + 1

    read_pizza = pizza_type_crud.get_pizza_type_by_id(
        created_pizza_id,
        db
    )

    assert read_pizza.id == created_pizza_id
    assert read_pizza.name == 'TestPizza'
    assert read_pizza.price == PIZZA_PRICE

    pizza_type_crud.delete_pizza_type_by_id(
        created_pizza_id,
        db
    )

    deleted_pizza = pizza_type_crud.get_pizza_type_by_id(
        created_pizza_id,
        db
    )

    assert deleted_pizza is None

    dough_crud.delete_dough_by_id(
        created_dough.id,
        db
    )


def test_get_all_pizza_types_returns_list(db):
    pizza_types = pizza_type_crud.get_all_pizza_types(db)

    assert isinstance(pizza_types, list)


def test_get_pizza_type_by_name(db):
    dough = DoughCreateSchema(
        name='NameTestDough',
        price=2.0,
        description='test',
        stock=5
    )

    created_dough = dough_crud.create_dough(
        dough,
        db
    )

    pizza = PizzaTypeCreateSchema(
        name='NameTestPizza',
        price=11.0,
        description='test',
        dough_id=created_dough.id
    )

    created_pizza = pizza_type_crud.create_pizza_type(
        pizza,
        db
    )

    found = pizza_type_crud.get_pizza_type_by_name(
        'NameTestPizza',
        db
    )

    assert found is not None
    assert found.id == created_pizza.id

    pizza_type_crud.delete_pizza_type_by_id(
        created_pizza.id,
        db
    )

    dough_crud.delete_dough_by_id(
        created_dough.id,
        db
    )


def test_get_dough_by_name(db):
    dough = DoughCreateSchema(
        name='UniqueDough',
        price=3.0,
        description='test',
        stock=5
    )

    created = dough_crud.create_dough(
        dough,
        db
    )

    found = dough_crud.get_dough_by_name(
        'UniqueDough',
        db
    )

    assert found is not None
    assert found.id == created.id

    dough_crud.delete_dough_by_id(
        created.id,
        db
    )


def test_get_all_doughs(db):
    doughs = dough_crud.get_all_doughs(db)

    assert isinstance(doughs, list)


def test_update_dough(db):
    dough = DoughCreateSchema(
        name='OldDough',
        price=2.0,
        description='old',
        stock=5
    )

    created = dough_crud.create_dough(
        dough,
        db
    )

    changed = DoughCreateSchema(
        name='NewDough',
        price=4.0,
        description='new',
        stock=20
    )

    updated = dough_crud.update_dough(
        created,
        changed,
        db
    )

    assert updated.name == 'NewDough'
    assert updated.price == UPDATED_DOUGH_PRICE
    assert updated.stock == UPDATED_DOUGH_STOCK

    dough_crud.delete_dough_by_id(
        created.id,
        db
    )


def test_update_pizza_type(db):
    dough = DoughCreateSchema(
        name='UpdateDough',
        price=2.0,
        description='test',
        stock=5
    )

    created_dough = dough_crud.create_dough(
        dough,
        db
    )

    pizza = PizzaTypeCreateSchema(
        name='OldPizza',
        price=10.0,
        description='old',
        dough_id=created_dough.id
    )

    created_pizza = pizza_type_crud.create_pizza_type(
        pizza,
        db
    )

    changed = PizzaTypeCreateSchema(
        name='NewPizza',
        price=15.0,
        description='new',
        dough_id=created_dough.id
    )

    updated = pizza_type_crud.update_pizza_type(
        created_pizza,
        changed,
        db
    )

    assert updated.name == 'NewPizza'
    assert updated.price == UPDATED_PIZZA_PRICE

    pizza_type_crud.delete_pizza_type_by_id(
        created_pizza.id,
        db
    )

    dough_crud.delete_dough_by_id(
        created_dough.id,
        db
    )
