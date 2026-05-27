import pytest

import app.api.v1.endpoints.pizza_type.crud as pizza_type_crud
import app.api.v1.endpoints.dough.crud as dough_crud

from app.api.v1.endpoints.pizza_type.schemas import PizzaTypeCreateSchema
from app.api.v1.endpoints.dough.schemas import DoughCreateSchema

from app.database.connection import SessionLocal


PIZZA_PRICE = 10.5
@pytest.fixture(scope='module')
def db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_pizza_type_create_read_delete(db):
# dough create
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
#pizza type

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
#pizza delete

    pizza_type_crud.delete_pizza_type_by_id(
        created_pizza_id,
        db
    )

    deleted_pizza = pizza_type_crud.get_pizza_type_by_id(
        created_pizza_id,
        db
    )

    assert deleted_pizza is None

  #dough deleted
    dough_crud.delete_dough_by_id(
        created_dough.id,
        db
    )