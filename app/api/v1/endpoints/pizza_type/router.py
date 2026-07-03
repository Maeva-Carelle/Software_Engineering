import logging
import uuid
from typing import List, TypeVar, Annotated

from fastapi import APIRouter, Depends, Request, Response, status, HTTPException
from sqlalchemy.orm import Session

import app.api.v1.endpoints.dough.crud as dough_crud
import app.api.v1.endpoints.pizza_type.crud as pizza_type_crud
import app.api.v1.endpoints.sauce.crud as sauce_crud
import app.api.v1.endpoints.topping.crud as topping_crud
from app.api.v1.endpoints.dough.schemas import DoughSchema
from app.api.v1.endpoints.pizza_type.schemas import \
    JoinedPizzaTypeQuantitySchema, \
    PizzaTypeSchema, \
    PizzaTypeCreateSchema, \
    PizzaTypeToppingQuantityCreateSchema
from app.database.connection import SessionLocal

ITEM_NOT_FOUND = 'Item not found' # SonarQube-Korrektur: Konstante statt mehrfacher Verwendung derselben Fehlermeldung.

logger = logging.getLogger(__name__)
router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get('', response_model=List[PizzaTypeSchema], tags=['pizza_type'])
def get_all_pizza_types(db: Annotated[Session, Depends(get_db)]):
    pizza_types = pizza_type_crud.get_all_pizza_types(db)
    return pizza_types


@router.post('', response_model=PizzaTypeSchema, tags=['pizza_type'])
def create_pizza_type(
        pizza_type: PizzaTypeCreateSchema, request: Request,
        response: Response, db: Annotated[Session, Depends(get_db)],
):
    logger.info(
        f"Attempting to create pizza type with "
        f"name='{pizza_type.name}' and dough_id={pizza_type.dough_id}"
    )

    pizza_type_found = pizza_type_crud.get_pizza_type_by_name(
        pizza_type.name,
        db,
    )

    if pizza_type_found:
        logger.warning(
            f"Conflict while creating pizza type: "
            f"name='{pizza_type.name}' already exists"
        )
        raise HTTPException(status_code=status.HTTP_409_CONFLICT)

    dough = dough_crud.get_dough_by_id(pizza_type.dough_id, db)

    if not dough:
        logger.warning(
            f'Pizza type creation failed: '
            f'dough id={pizza_type.dough_id} not found'
        )
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    if pizza_type.sauce_id is None:
        default_sauce = sauce_crud.get_or_create_default_sauce(db)
        pizza_type.sauce_id = default_sauce.id
    else:
        sauce = sauce_crud.get_sauce_by_id(pizza_type.sauce_id, db)
        if not sauce:
            logger.warning(
                f'Pizza type creation failed: '
                f'sauce id={pizza_type.sauce_id} not found'
            )
            raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    new_pizza_type = pizza_type_crud.create_pizza_type(
        pizza_type,
        db,
    )

    logger.info(
        f"Pizza type created successfully: "
        f"id={new_pizza_type.id}, "
        f"name='{new_pizza_type.name}'"
    )

    response.status_code = status.HTTP_201_CREATED
    return new_pizza_type
@router.put('/{pizza_type_id}', response_model=PizzaTypeSchema, tags=['pizza_type'])
def update_pizza_type(
        pizza_type_id: uuid.UUID,
        changed_pizza_type: PizzaTypeCreateSchema,
        request: Request,
        response: Response,
        db: Annotated[Session, Depends(get_db)],
):
    logger.info(
        f'Attempting to update pizza type id={pizza_type_id}'
    )

    pizza_type_found = pizza_type_crud.get_pizza_type_by_id(
        pizza_type_id,
        db,
    )

    updated_pizza_type = None

    if pizza_type_found:
        if changed_pizza_type.sauce_id is None:
            default_sauce = sauce_crud.get_or_create_default_sauce(db)
            changed_pizza_type.sauce_id = default_sauce.id
        else:
            sauce = sauce_crud.get_sauce_by_id(changed_pizza_type.sauce_id, db)
            if not sauce:
                logger.warning(
                    f'Update failed: '
                    f'sauce id={changed_pizza_type.sauce_id} not found'
                )
                raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

        if pizza_type_found.name == changed_pizza_type.name:
            pizza_type_crud.update_pizza_type(
                pizza_type_found,
                changed_pizza_type,
                db,
            )

            logger.info(
                f'Pizza type id={pizza_type_id} updated successfully'
            )

            return Response(status_code=status.HTTP_204_NO_CONTENT)

        pizza_type_name_found = pizza_type_crud.get_pizza_type_by_name(
            changed_pizza_type.name,
            db,
        )

        if pizza_type_name_found:
            logger.warning(
                f"Conflict while updating pizza type "
                f"id={pizza_type_id}: "
                f"name='{changed_pizza_type.name}' already exists"
            )
            raise HTTPException(status_code=status.HTTP_409_CONFLICT)

        updated_pizza_type = pizza_type_crud.create_pizza_type(
            changed_pizza_type,
            db,
        )

        logger.info(
            f'Pizza type recreated successfully: '
            f'id={updated_pizza_type.id}'
        )

        response.status_code = status.HTTP_201_CREATED

    else:
        logger.warning(
            f'Update failed: '
            f'pizza type id={pizza_type_id} not found'
        )
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    return updated_pizza_type

@router.get('/{pizza_type_id}', response_model=PizzaTypeSchema, tags=['pizza_type'])
def get_pizza_type(
        pizza_type_id: uuid.UUID,
        db: Annotated[Session, Depends(get_db)],
):
    pizza_type = pizza_type_crud.get_pizza_type_by_id(pizza_type_id, db)

    if not pizza_type:
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    return pizza_type


@router.delete('/{pizza_type_id}', response_model=None, tags=['pizza_type'])
def delete_pizza_type(
        pizza_type_id: uuid.UUID,
        db: Annotated[Session, Depends(get_db)],
):
    logger.info(
        f'Attempting to delete pizza type id={pizza_type_id}'
    )

    pizza_type = pizza_type_crud.get_pizza_type_by_id(
        pizza_type_id,
        db,
    )

    if not pizza_type:
        logger.warning(
            f'Delete failed: '
            f'pizza type id={pizza_type_id} not found'
        )
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    pizza_type_crud.delete_pizza_type_by_id(
        pizza_type_id,
        db,
    )

    logger.info(
        f'Pizza type id={pizza_type_id} deleted successfully'
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)

# Due to mypy error, this workaround is needed for Union
# see pull request https://github.com/python/mypy/pull/8779
# should be fixed in near future
MyPyEitherItem = TypeVar(
    'MyPyEitherItem',
    List[PizzaTypeToppingQuantityCreateSchema],
    List[JoinedPizzaTypeQuantitySchema],
    None,
)


@router.get(
    '/{pizza_type_id}/toppings',
    response_model=MyPyEitherItem,
    tags=['pizza_type'],
)
def get_pizza_type_toppings(
        pizza_type_id: uuid.UUID,
        response: Response,
        db: Annotated[Session, Depends(get_db)],
        join: bool = False,
):
    pizza_type = pizza_type_crud.get_pizza_type_by_id(pizza_type_id, db)

    if not pizza_type:
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    toppings = pizza_type.toppings
    if join:
        toppings = pizza_type_crud.get_joined_topping_quantities_by_pizza_type(pizza_type.id, db)

    return toppings


@router.post(
    '/{pizza_type_id}/toppings',
    response_model=PizzaTypeToppingQuantityCreateSchema,
    status_code=status.HTTP_201_CREATED,
    tags=['pizza_type'],
)
def create_pizza_type_topping(
        pizza_type_id: uuid.UUID,
        topping_quantity: PizzaTypeToppingQuantityCreateSchema,
        request: Request,
        response: Response,
        db: Annotated[Session, Depends(get_db)],
):
    logger.info(
        f'Attempting to add topping '
        f'{topping_quantity.topping_id} '
        f'to pizza type {pizza_type_id}'
    )

    pizza_type = pizza_type_crud.get_pizza_type_by_id(
        pizza_type_id,
        db,
    )

    if not pizza_type:
        logger.warning(
            f'Pizza type {pizza_type_id} '
            f'not found while adding topping'
        )
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    if not topping_crud.get_topping_by_id(
            topping_quantity.topping_id,
            db,
    ):
        logger.warning(
            f'Topping {topping_quantity.topping_id} '
            f'not found for pizza type {pizza_type_id}'
        )
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    topping_quantity_found = pizza_type_crud.get_topping_quantity_by_id(
        pizza_type_id,
        topping_quantity.topping_id,
        db,
    )

    if topping_quantity_found:
        logger.warning(
            f'Topping {topping_quantity.topping_id} '
            f'already assigned to pizza type {pizza_type_id}'
        )
        raise HTTPException(status_code=status.HTTP_409_CONFLICT)

    new_topping_quantity = pizza_type_crud.create_topping_quantity(
        pizza_type,
        topping_quantity,
        db,
    )

    logger.info(
        f'Topping {topping_quantity.topping_id} '
        f'added successfully to pizza type {pizza_type_id}'
    )

    return new_topping_quantity

@router.get(
    '/{pizza_type_id}/dough',
    response_model=DoughSchema,
    tags=['pizza_type'],
)
def get_pizza_type_dough(
        pizza_type_id: uuid.UUID,
        response: Response,
        db: Annotated[Session, Depends(get_db)],
):
    pizza_type = pizza_type_crud.get_pizza_type_by_id(pizza_type_id, db)

    if not pizza_type:
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    dough = pizza_type.dough

    return dough
