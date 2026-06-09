import uuid
import logging
from typing import List, Annotated

from fastapi import APIRouter, Depends, Request, Response, status, HTTPException
from sqlalchemy.orm import Session

import app.api.v1.endpoints.dough.crud as dough_crud
from app.api.v1.endpoints.dough.schemas import DoughSchema, DoughCreateSchema, DoughListItemSchema
from app.database.connection import SessionLocal

ITEM_NOT_FOUND = 'Item not found' # SonarQube-Korrektur: Konstante statt mehrfacher Verwendung derselben Fehlermeldung.

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get('', response_model=List[DoughListItemSchema], tags=['dough'])
def get_all_doughs(db: Annotated[Session, Depends(get_db)]):
    return dough_crud.get_all_doughs(db)


@router.post('', response_model=DoughSchema, status_code=status.HTTP_201_CREATED, tags=['dough'])
def create_dough(dough: DoughCreateSchema,
                 request: Request,
                 db: Annotated[Session, Depends(get_db)],
                 ):
    dough_found = dough_crud.get_dough_by_name(dough.name, db)
    if dough_found:
        logging.warning('Dough with name {} already exists when trying to create dough'.format(dough.name))
        raise HTTPException(status_code=status.HTTP_409_CONFLICT)

    new_dough = dough_crud.create_dough(dough, db)
    return new_dough


@router.put('/{dough_id}', response_model=DoughSchema, tags=['dough'])
def update_dough(
        dough_id: uuid.UUID,
        changed_dough: DoughCreateSchema,
        request: Request,
        response: Response,
        db: Annotated[Session, Depends(get_db)],
):
    dough_found = dough_crud.get_dough_by_id(dough_id, db)
    updated_dough = None

    if dough_found:
        if dough_found.name == changed_dough.name:
            dough_crud.update_dough(dough_found, changed_dough, db)
            logging.info('Dough {} updated with name {}'.format(dough_id, changed_dough.name))
            return Response(status_code=status.HTTP_204_NO_CONTENT)
        else:
            dough_name_found = dough_crud.get_dough_by_name(changed_dough.name, db)
            if dough_name_found:
                logging.warning(
                    'Dough with name {} already exists when trying to update dough {}'.format(changed_dough.name,
                                                                                              dough_id))
                raise HTTPException(status_code=status.HTTP_409_CONFLICT)
            else:
                updated_dough = dough_crud.create_dough(changed_dough, db)
                response.status_code = status.HTTP_201_CREATED
    else:
        logging.error('Dough {} not found when trying to update dough'.format(dough_id))
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    return updated_dough


@router.get('/{dough_id}', response_model=DoughSchema, tags=['dough'])
def get_dough(dough_id: uuid.UUID,
              db: Annotated[Session, Depends(get_db)],
              ):
    dough = dough_crud.get_dough_by_id(dough_id, db)

    if not dough:
        logging.error('Dough {} not found when trying to get dough'.format(dough_id))
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)
    return dough


@router.delete('/{dough_id}', response_model=None, tags=['dough'])
def delete_dough(dough_id: uuid.UUID, db: Annotated[Session, Depends(get_db)]):
    dough = dough_crud.get_dough_by_id(dough_id, db)

    if not dough:
        logging.error('Dough {} not found when trying to delete dough'.format(dough_id))
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    dough_crud.delete_dough_by_id(dough_id, db)
    logging.info('Dough {} deleted'.format(dough_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
