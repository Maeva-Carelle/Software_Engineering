import uuid

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.api.v1.endpoints.sauce.crud as sauce_crud
from app.api.v1.endpoints.sauce.schemas import SauceCreateSchema, SpiceLevel
from app.database.connection import SessionLocal


INITIAL_PRICE = 2.50
INITIAL_STOCK = 20
UPDATED_PRICE = 3.50
UPDATED_STOCK = 30


@pytest.fixture(scope='module')
def db():
    database = SessionLocal()
    try:
        yield database
    finally:
        database.close()


def create_sauce_schema(name: str) -> SauceCreateSchema:
    return SauceCreateSchema(
        name=name,
        price=INITIAL_PRICE,
        description='Integration test sauce',
        stock=INITIAL_STOCK,
        spice_level=SpiceLevel.MILD,
    )


def test_create_and_get_sauce_by_id(db: Session):
    sauce_name = 'Test Sauce {}'.format(uuid.uuid4())
    schema = create_sauce_schema(sauce_name)

    created_sauce = sauce_crud.create_sauce(schema, db)

    try:
        found_sauce = sauce_crud.get_sauce_by_id(created_sauce.id, db)

        assert found_sauce is not None
        assert found_sauce.id == created_sauce.id
        assert found_sauce.name == sauce_name
        assert found_sauce.price == INITIAL_PRICE
        assert found_sauce.description == schema.description
        assert found_sauce.stock == INITIAL_STOCK
        assert found_sauce.spice_level == SpiceLevel.MILD
    finally:
        sauce_crud.delete_sauce_by_id(created_sauce.id, db)


def test_get_sauce_by_name(db: Session):
    sauce_name = 'Name Test Sauce {}'.format(uuid.uuid4())
    schema = create_sauce_schema(sauce_name)

    created_sauce = sauce_crud.create_sauce(schema, db)

    try:
        found_sauce = sauce_crud.get_sauce_by_name(sauce_name, db)

        assert found_sauce is not None
        assert found_sauce.id == created_sauce.id
        assert found_sauce.name == sauce_name
    finally:
        sauce_crud.delete_sauce_by_id(created_sauce.id, db)


def test_get_all_sauces(db: Session):
    sauce_name = 'List Test Sauce {}'.format(uuid.uuid4())
    schema = create_sauce_schema(sauce_name)

    created_sauce = sauce_crud.create_sauce(schema, db)

    try:
        sauces = sauce_crud.get_all_sauces(db)

        sauce_ids = [sauce.id for sauce in sauces]

        assert created_sauce.id in sauce_ids
    finally:
        sauce_crud.delete_sauce_by_id(created_sauce.id, db)


def test_update_sauce(db: Session):
    original_name = 'Original Sauce {}'.format(uuid.uuid4())
    original_schema = create_sauce_schema(original_name)

    created_sauce = sauce_crud.create_sauce(original_schema, db)

    updated_schema = SauceCreateSchema(
        name='Updated Sauce {}'.format(uuid.uuid4()),
        price=UPDATED_PRICE,
        description='Updated integration test sauce',
        stock=UPDATED_STOCK,
        spice_level=SpiceLevel.HOT,
    )

    try:
        updated_sauce = sauce_crud.update_sauce(
            created_sauce,
            updated_schema,
            db,
        )

        assert updated_sauce.id == created_sauce.id
        assert updated_sauce.name == updated_schema.name
        assert updated_sauce.price == UPDATED_PRICE
        assert updated_sauce.description == updated_schema.description
        assert updated_sauce.stock == UPDATED_STOCK
        assert updated_sauce.spice_level == SpiceLevel.HOT
    finally:
        sauce_crud.delete_sauce_by_id(created_sauce.id, db)


def test_delete_sauce(db: Session):
    sauce_name = 'Delete Test Sauce {}'.format(uuid.uuid4())
    schema = create_sauce_schema(sauce_name)

    created_sauce = sauce_crud.create_sauce(schema, db)
    sauce_id = created_sauce.id

    sauce_crud.delete_sauce_by_id(sauce_id, db)

    deleted_sauce = sauce_crud.get_sauce_by_id(sauce_id, db)

    assert deleted_sauce is None


def test_get_unknown_sauce_returns_none(db: Session):
    unknown_sauce_id = uuid.uuid4()

    sauce = sauce_crud.get_sauce_by_id(unknown_sauce_id, db)

    assert sauce is None


def test_get_unknown_sauce_name_returns_none(db: Session):
    unknown_name = 'Unknown Sauce {}'.format(uuid.uuid4())

    sauce = sauce_crud.get_sauce_by_name(unknown_name, db)

    assert sauce is None


def test_duplicate_sauce_name_is_not_allowed(db: Session):
    sauce_name = 'Duplicate Sauce {}'.format(uuid.uuid4())
    first_schema = create_sauce_schema(sauce_name)
    duplicate_schema = create_sauce_schema(sauce_name)

    first_sauce = sauce_crud.create_sauce(first_schema, db)
    first_sauce_id = first_sauce.id

    try:
        with pytest.raises(IntegrityError):
            sauce_crud.create_sauce(duplicate_schema, db)

        db.rollback()
    finally:
        existing_sauce = sauce_crud.get_sauce_by_id(first_sauce_id, db)

        if existing_sauce:
            sauce_crud.delete_sauce_by_id(first_sauce_id, db)