import uuid
import logging
from typing import List, Annotated

from fastapi import APIRouter, Depends, Request, Response, status, HTTPException
from sqlalchemy.orm import Session

import app.api.v1.endpoints.sauce.crud as sauce_crud
from app.api.v1.endpoints.sauce.schemas import SauceSchema, SauceCreateSchema, SauceListItemSchema
from app.database.connection import SessionLocal

ITEM_NOT_FOUND = 'Item not found'

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get('', response_model=List[SauceListItemSchema], tags=['sauce'])
def get_all_sauces(db: Annotated[Session, Depends(get_db)]):
    return sauce_crud.get_all_sauces(db)


@router.post('', response_model=SauceSchema, status_code=status.HTTP_201_CREATED, tags=['sauce'])
def create_sauce(
        sauce: SauceCreateSchema,
        request: Request,
        db: Annotated[Session, Depends(get_db)],
):
    sauce_found = sauce_crud.get_sauce_by_name(sauce.name, db)
    if sauce_found:
        logging.warning('Sauce with name {} already exists when trying to create sauce'.format(sauce.name))
        raise HTTPException(status_code=status.HTTP_409_CONFLICT)

    new_sauce = sauce_crud.create_sauce(sauce, db)
    return new_sauce


@router.get('/{sauce_id}', response_model=SauceSchema, tags=['sauce'])
def get_sauce(
        sauce_id: uuid.UUID,
        db: Annotated[Session, Depends(get_db)],
):
    sauce = sauce_crud.get_sauce_by_id(sauce_id, db)
    if not sauce:
        logging.error('Sauce {} not found when trying to get sauce'.format(sauce_id))
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)
    return sauce


@router.put('/{sauce_id}', response_model=SauceSchema, tags=['sauce'])
def update_sauce(
        sauce_id: uuid.UUID,
        changed_sauce: SauceCreateSchema,
        request: Request,
        response: Response,
        db: Annotated[Session, Depends(get_db)],
):
    sauce_found = sauce_crud.get_sauce_by_id(sauce_id, db)

    if not sauce_found:
        logging.error('Sauce {} not found when trying to update sauce'.format(sauce_id))
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    if sauce_found.name != changed_sauce.name:
        sauce_name_found = sauce_crud.get_sauce_by_name(changed_sauce.name, db)
        if sauce_name_found:
            logging.warning(
                'Sauce with name {} already exists when trying to update sauce {}'.format(
                    changed_sauce.name, sauce_id
                )
            )
            raise HTTPException(status_code=status.HTTP_409_CONFLICT)

    updated_sauce = sauce_crud.update_sauce(sauce_found, changed_sauce, db)
    logging.info('Sauce {} updated with name {}'.format(sauce_id, changed_sauce.name))
    return updated_sauce


@router.delete('/{sauce_id}', response_model=None, tags=['sauce'])
def delete_sauce(sauce_id: uuid.UUID, db: Annotated[Session, Depends(get_db)]):
    sauce = sauce_crud.get_sauce_by_id(sauce_id, db)
    if not sauce:
        logging.error('Sauce {} not found when trying to delete sauce'.format(sauce_id))
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    sauce_crud.delete_sauce_by_id(sauce_id, db)
    logging.info('Sauce {} deleted'.format(sauce_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
