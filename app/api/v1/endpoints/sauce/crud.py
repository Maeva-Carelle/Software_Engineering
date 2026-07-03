import uuid
import logging

from sqlalchemy.orm import Session

from app.api.v1.endpoints.sauce.schemas import SauceCreateSchema, SpiceLevel
from app.database.models import Sauce

DEFAULT_SAUCE_NAME = 'Tomato'


def create_sauce(schema: SauceCreateSchema, db: Session):
    entity = Sauce(**schema.dict())
    db.add(entity)
    db.commit()
    logging.info('Sauce created with name {}'.format(entity.name))
    return entity


def get_sauce_by_id(sauce_id: uuid.UUID, db: Session):
    entity = db.query(Sauce).filter(Sauce.id == sauce_id).first()
    return entity


def get_sauce_by_name(sauce_name: str, db: Session):
    entity = db.query(Sauce).filter(Sauce.name == sauce_name).first()
    return entity


def get_all_sauces(db: Session):
    return db.query(Sauce).all()


def get_or_create_default_sauce(db: Session):
    sauce = get_sauce_by_name(DEFAULT_SAUCE_NAME, db)
    if not sauce:
        sauce = create_sauce(
            SauceCreateSchema(
                name=DEFAULT_SAUCE_NAME,
                price=1.00,
                description='Default tomato sauce',
                stock=100,
                spice_level=SpiceLevel.MILD,
            ),
            db,
        )
    return sauce


def update_sauce(sauce: Sauce, changed_sauce: SauceCreateSchema, db: Session):
    for key, value in changed_sauce.dict().items():
        setattr(sauce, key, value)

    db.commit()
    db.refresh(sauce)
    return sauce


def delete_sauce_by_id(sauce_id: uuid.UUID, db: Session):
    entity = get_sauce_by_id(sauce_id, db)
    if entity:
        db.delete(entity)
        db.commit()
