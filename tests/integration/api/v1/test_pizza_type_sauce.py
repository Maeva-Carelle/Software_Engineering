import uuid

import pytest
from sqlalchemy.orm import Session

import app.api.v1.endpoints.dough.crud as dough_crud
import app.api.v1.endpoints.pizza_type.crud as pizza_type_crud
import app.api.v1.endpoints.sauce.crud as sauce_crud
from app.api.v1.endpoints.dough.schemas import DoughCreateSchema
from app.api.v1.endpoints.pizza_type.schemas import PizzaTypeCreateSchema
from app.api.v1.endpoints.sauce.schemas import SauceCreateSchema, SpiceLevel
from app.database.connection import SessionLocal


PRICE = 2.50
STOCK = 20
DEFAULT_SAUCE_NAME = 'Tomato'


@pytest.fixture(scope='module')
def db():
    database = SessionLocal()
    try:
        yield database
    finally:
        database.close()


def create_dough(db: Session):
    dough_schema = DoughCreateSchema(
        name='Test Dough {}'.format(uuid.uuid4()),
        price=PRICE,
        description='Test dough for pizza type sauce integration test',
        stock=STOCK,
    )
    return dough_crud.create_dough(dough_schema, db)


def create_sauce(db: Session, name_prefix: str = 'Test Sauce'):
    sauce_schema = SauceCreateSchema(
        name='{} {}'.format(name_prefix, uuid.uuid4()),
        price=PRICE,
        description='Test sauce for pizza type integration test',
        stock=STOCK,
        spice_level=SpiceLevel.MILD,
    )
    return sauce_crud.create_sauce(sauce_schema, db)


def create_pizza_type_schema(dough_id, sauce_id=None):
    return PizzaTypeCreateSchema(
        name='Test Pizza Type {}'.format(uuid.uuid4()),
        price=PRICE,
        description='Test pizza type with sauce',
        dough_id=dough_id,
        sauce_id=sauce_id,
    )


def test_create_pizza_type_with_sauce_id(db: Session):
    dough = create_dough(db)
    sauce = create_sauce(db)

    pizza_type_schema = create_pizza_type_schema(
        dough_id=dough.id,
        sauce_id=sauce.id,
    )

    pizza_type = pizza_type_crud.create_pizza_type(pizza_type_schema, db)

    try:
        found_pizza_type = pizza_type_crud.get_pizza_type_by_id(
            pizza_type.id,
            db,
        )

        assert found_pizza_type is not None
        assert found_pizza_type.sauce_id == sauce.id
        assert found_pizza_type.sauce.id == sauce.id
        assert found_pizza_type.sauce.name == sauce.name

    finally:
        pizza_type_crud.delete_pizza_type_by_id(pizza_type.id, db)
        sauce_crud.delete_sauce_by_id(sauce.id, db)
        dough_crud.delete_dough_by_id(dough.id, db)


def test_create_pizza_type_without_sauce_uses_default_tomato_sauce(db: Session):
    dough = create_dough(db)

    pizza_type_schema = create_pizza_type_schema(
        dough_id=dough.id,
        sauce_id=None,
    )

    pizza_type = pizza_type_crud.create_pizza_type(pizza_type_schema, db)

    try:
        found_pizza_type = pizza_type_crud.get_pizza_type_by_id(
            pizza_type.id,
            db,
        )

        assert found_pizza_type is not None
        assert found_pizza_type.sauce is not None
        assert found_pizza_type.sauce.name == DEFAULT_SAUCE_NAME

    finally:
        pizza_type_crud.delete_pizza_type_by_id(pizza_type.id, db)
        dough_crud.delete_dough_by_id(dough.id, db)


def test_update_pizza_type_changes_sauce(db: Session):
    dough = create_dough(db)
    first_sauce = create_sauce(db, 'First Sauce')
    second_sauce = create_sauce(db, 'Second Sauce')

    pizza_type_schema = create_pizza_type_schema(
        dough_id=dough.id,
        sauce_id=first_sauce.id,
    )

    pizza_type = pizza_type_crud.create_pizza_type(pizza_type_schema, db)

    changed_pizza_type_schema = PizzaTypeCreateSchema(
        name='Updated Pizza Type {}'.format(uuid.uuid4()),
        price=PRICE,
        description='Updated pizza type with another sauce',
        dough_id=dough.id,
        sauce_id=second_sauce.id,
    )

    try:
        updated_pizza_type = pizza_type_crud.update_pizza_type(
            pizza_type,
            changed_pizza_type_schema,
            db,
        )

        assert updated_pizza_type.sauce_id == second_sauce.id
        assert updated_pizza_type.sauce.id == second_sauce.id
        assert updated_pizza_type.sauce.name == second_sauce.name

    finally:
        pizza_type_crud.delete_pizza_type_by_id(pizza_type.id, db)
        sauce_crud.delete_sauce_by_id(first_sauce.id, db)
        sauce_crud.delete_sauce_by_id(second_sauce.id, db)
        dough_crud.delete_dough_by_id(dough.id, db)


def test_get_all_pizza_types_includes_sauce_information(db: Session):
    dough = create_dough(db)
    sauce = create_sauce(db)

    pizza_type_schema = create_pizza_type_schema(
        dough_id=dough.id,
        sauce_id=sauce.id,
    )

    pizza_type = pizza_type_crud.create_pizza_type(pizza_type_schema, db)

    try:
        pizza_types = pizza_type_crud.get_all_pizza_types(db)

        found_pizza_type = None

        for current_pizza_type in pizza_types:
            if current_pizza_type.id == pizza_type.id:
                found_pizza_type = current_pizza_type

        assert found_pizza_type is not None
        assert found_pizza_type.sauce is not None
        assert found_pizza_type.sauce.id == sauce.id
        assert found_pizza_type.sauce.name == sauce.name

    finally:
        pizza_type_crud.delete_pizza_type_by_id(pizza_type.id, db)
        sauce_crud.delete_sauce_by_id(sauce.id, db)
        dough_crud.delete_dough_by_id(dough.id, db)