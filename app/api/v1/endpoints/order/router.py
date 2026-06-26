import uuid
import logging
from typing import List, Optional, TypeVar, Annotated

from fastapi import APIRouter, Depends, Request, Response, status, HTTPException
from sqlalchemy.orm import Session

import app.api.v1.endpoints.beverage.crud as beverage_crud
import app.api.v1.endpoints.pizza_type.crud as pizza_type_crud
import app.api.v1.endpoints.user.crud as user_crud
import app.api.v1.endpoints.order.crud as order_crud
from app.api.v1.endpoints.order.stock_logic import stock_beverage_crud
from app.api.v1.endpoints.order.stock_logic import stock_ingredients_crud
from app.api.v1.endpoints.order.schemas \
    import OrderSchema, PizzaCreateSchema, JoinedPizzaPizzaTypeSchema, \
    PizzaWithoutPizzaTypeSchema, OrderBeverageQuantityCreateSchema, JoinedOrderBeverageQuantitySchema, \
    OrderPriceSchema, OrderBeverageQuantityBaseSchema, OrderCreateSchema
from app.api.v1.endpoints.user.schemas import UserSchema
from app.database.connection import SessionLocal
from app.database.models import OrderStatus

ITEM_NOT_FOUND = 'Item not found' # SonarQube-Korrektur: Konstante statt mehrfacher Verwendung derselben Fehlermeldung.

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get('', response_model=List[OrderSchema], tags=['order'])
def get_all_orders(
        db: Annotated[Session, Depends(get_db)],
        order_status: Optional[str] = None,
):
    # Kein Filter gesetzt, dann alle Bestellungen anzeigen
    if order_status is None:
        return order_crud.get_all_orders(db)

    order_status = order_status.upper()

    # Fehlercode 400, wenn Status nicht existiert
    if order_status not in OrderStatus.__members__:
        logging.warning(
            'Orders could not be filtered because status {} does not exist.'.format(order_status)
        )
        raise HTTPException(status_code=400, detail='Status {} does not exist'.format(order_status))

    return order_crud.get_all_orders(db, OrderStatus(order_status))


@router.post('', response_model=OrderSchema, status_code=status.HTTP_201_CREATED, tags=['order'])
def create_order(order: OrderCreateSchema, db: Annotated[Session, Depends(get_db)],
                 copy_order_id: Optional[uuid.UUID] = None):
    if user_crud.get_user_by_id(order.user_id, db) is None:
        logging.error(
            'Order could not be created, because user with id {} does not exist.'.format(order.user_id)
        )
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    # Create Order
    new_order = order_crud.create_order(order, db)

    logging.info(
        'Order {} was created for user {}.'.format(
      new_order.id,
            new_order.user_id,
        )
    )

    # Check if Copy Order is specified
    if copy_order_id is None:
        return new_order

    # Check Copy Order
    copy_order = order_crud.get_order_by_id(copy_order_id, db)
    if not copy_order:
        logging.error(
            'Order could not be copied, because order with id {} does not exist.'.format(copy_order_id)
        )
        order_crud.delete_order_by_id(new_order.id, db)
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    # Copy Pizzas
    for pizza in copy_order.pizzas:
        pizza_type = pizza.pizza_type
        if not stock_ingredients_crud.ingredients_are_available(pizza_type):
            # Not enough Stock
            logging.warning(
                'Order {} could not be copied because there are not enough '
                'ingredients available for pizza type {}.'.format(
              copy_order_id,
                    pizza_type.id,
                )
            )
            order_crud.delete_order_by_id(new_order.id, db)
            raise HTTPException(status_code=409, detail='Conflict')

        order_crud.add_pizza_to_order(new_order, pizza_type, db)
        stock_ingredients_crud.reduce_stock_of_ingredients(pizza_type, db)

    # Copy Beverages
    for beverage_quantity in copy_order.beverages:
        schema = OrderBeverageQuantityCreateSchema(
            **{'quantity': beverage_quantity.quantity, 'beverage_id': beverage_quantity.beverage_id})
        if not stock_beverage_crud.change_stock_of_beverage(beverage_quantity.beverage_id,
                                                            -beverage_quantity.quantity, db):
            logging.warning(
                'Order {} could not be copied because there is not enough '
                'stock available for beverage {}.'.format(
                    copy_order_id,
                    beverage_quantity.beverage_id,
                )
            )
            # Not enough Stock
            order_crud.delete_order_by_id(new_order.id, db)
            raise HTTPException(status_code=409, detail='Conflict')

        order_crud.create_beverage_quantity(new_order, schema, db)

    return new_order


@router.get('/{order_id}', response_model=OrderSchema, tags=['order'])
def get_order(
        order_id: uuid.UUID,
        db: Annotated[Session, Depends(get_db)]):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    return order


@router.delete('/{order_id}', response_model=None, tags=['order'])
def delete_order(
        order_id: uuid.UUID,
        db: Annotated[Session, Depends(get_db)],
):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        logging.error(
            'Deleting unsuccessful. Order {} could not be deleted because it does not exist.'.format(
                order_id
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    ordered_pizzas = order.pizzas
    if ordered_pizzas:
        for pizza in ordered_pizzas:
            stock_ingredients_crud.increase_stock_of_ingredients(pizza.pizza_type, db)
    order_beverages = order_crud.get_joined_beverage_quantities_by_order(order_id, db)
    if order_beverages:
        for order_beverage in order_beverages:
            stock_beverage_crud.change_stock_of_beverage(order_beverage.beverage.id, order_beverage.quantity, db)
    order_crud.delete_order_by_id(order_id, db)
    logging.info('Order {} was deleted.'.format(order_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post('/{order_id}/pizzas', response_model=PizzaWithoutPizzaTypeSchema, tags=['order'])
def add_pizza_to_order(
        order_id: uuid.UUID,
        schema: PizzaCreateSchema,
        db: Annotated[Session, Depends(get_db)],
):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        logging.error(
            'Pizza type {} could not be added to order {}, because the order does not exist.'.format(
                schema.pizza_type_id,
                order_id
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    pizza_type = pizza_type_crud.get_pizza_type_by_id(schema.pizza_type_id, db)
    if not pizza_type:
        logging.error(
            'Pizza type {} could not be added to order {}, because the pizza does not exist.'.format(
                schema.pizza_type_id,
                order_id
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)
    if not stock_ingredients_crud.ingredients_are_available(pizza_type):
        logging.error(
            'Pizza type {} could not be added to order {}, because not enough ingredients are available'.format(
                schema.pizza_type_id,
                order_id
            )
        )
        return Response(status_code=status.HTTP_409_CONFLICT)
    stock_ingredients_crud.reduce_stock_of_ingredients(pizza_type, db)
    pizza = order_crud.add_pizza_to_order(order, pizza_type, db)
    logging.info(
        'Pizza {} with Pizza type {} was added to order {}'.format(
            pizza.id,
            schema.pizza_type_id,
            order_id
        )
    )
    return pizza


@router.get('/{order_id}/pizzas', response_model=List[JoinedPizzaPizzaTypeSchema], tags=['order'])
def get_pizzas_from_order(
        order_id: uuid.UUID,
        db: Annotated[Session, Depends(get_db)],
):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        logging.error(
            'Can not retrieve pizzas from order {}, because order does not exist.'.format(
                order_id
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    pizzas = order_crud.get_all_pizzas_of_order(order, db)
    logging.info(
        'Pizzas were retrieved from order {}.'.format(
            order_id
        )
    )
    return pizzas


@router.delete('/{order_id}/pizzas', response_model=None, tags=['order'])
def delete_pizza_from_order(
        order_id: uuid.UUID,
        pizza: PizzaWithoutPizzaTypeSchema,
        db: Annotated[Session, Depends(get_db)],
):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        logging.error(
            'Pizza {} could not be deleted from order {}, because order does not exist.'.format(
                pizza.id,
                order_id
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    pizza_entity = order_crud.get_pizza_by_id(pizza.id, db)
    if not pizza_entity:
        logging.error(
            'Pizza {} could not be deleted from order {}, because pizza does not exist.'.format(
                pizza.id,
                order_id
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    stock_ingredients_crud.increase_stock_of_ingredients(pizza_entity.pizza_type, db)

    if not order_crud.delete_pizza_from_order(order, pizza.id, db):
        logging.error(
            'Pizza {} could not be deleted because it is not part of order {}.'.format(
                pizza.id,
                order_id,
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    logging.info(
        'Pizza {} was deleted from order {}.'.format(
            pizza.id,
            order_id
        )
    )
    return Response(status_code=status.HTTP_200_OK)


# Due to mypy error, this workaround is needed for Union
# see pull request https://github.com/python/mypy/pull/8779
# should be fixed in near future
MyPyEitherItem = TypeVar(
    'MyPyEitherItem',
    List[OrderBeverageQuantityCreateSchema],
    List[JoinedOrderBeverageQuantitySchema],
    None,
)


@router.get(
    '/{order_id}/beverages',
    response_model=MyPyEitherItem,
    tags=['order'],
)
def get_order_beverages(
        order_id: uuid.UUID,
        db: Annotated[Session, Depends(get_db)],
        join: bool = False,
):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        logging.error(
            'Beverages could not be retrieved because order {} does not exist.'.format(
                order_id,
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    order = order_crud.get_order_by_id(order_id, db)

    beverages = order.beverages
    if join:
        beverages = order_crud.get_joined_beverage_quantities_by_order(order.id, db)

    logging.info(
       'Beverages were retrieved from order {} successfully.'.format(
            order_id,
        )
    )
    return beverages


@router.post(
    '/{order_id}/beverages',
    response_model=OrderBeverageQuantityCreateSchema,
    status_code=status.HTTP_201_CREATED,
    tags=['order'],
)
def create_order_beverage(
        order_id: uuid.UUID,
        beverage_quantity: OrderBeverageQuantityCreateSchema,
        request: Request,
        db: Annotated[Session, Depends(get_db)],
):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        logging.error(
            'Beverage {} could not be added because order {} does not exist.'.format(
                beverage_quantity.beverage_id,
                order_id,
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    # Check if new Quantity is valid
    if beverage_quantity.quantity <= 0:
        logging.error(
            'Beverage {} could not be added to order {} '
            'because beverage quantity is <=0.'.format(
                beverage_quantity.beverage_id,
                order_id,
            )
        )
        raise HTTPException(status_code=422)

    beverage = beverage_crud.get_beverage_by_id(beverage_quantity.beverage_id, db)
    if not beverage:
        logging.error(
            'Beverage {} could not be added to order {}, because beverage does not exist.'.format(
                beverage_quantity.beverage_id,
                order_id,
            )
        )
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)

    beverage_quantity_found = order_crud.get_beverage_quantity_by_id(order_id, beverage_quantity.beverage_id, db)
    if beverage_quantity_found:
        logging.warning(
            'Beverage {} could not be added to order {} '
            'because it is already part of the order.'.format(
                beverage_quantity.beverage_id,
                order_id,
            )
        )
        raise HTTPException(status_code=status.HTTP_409_CONFLICT)
    # Change Stock of Beverage if enough is available
    if not stock_beverage_crud.beverage_is_available(beverage_quantity.beverage_id, beverage_quantity.quantity, db):
        logging.warning(
            'Beverage {} could not be added to order {} because there is not enough stock available'.format(
                beverage_quantity.beverage_id,
                order_id,
            )
        )
        raise HTTPException(status_code=status.HTTP_409_CONFLICT)
    stock_beverage_crud.change_stock_of_beverage(beverage_quantity.beverage_id, -beverage_quantity.quantity, db)
    new_beverage_quantity = order_crud.create_beverage_quantity(order, beverage_quantity, db)
    logging.info(
        'Beverage {} was successfully added to order {}'.format(
            beverage_quantity.beverage_id,
            order_id,
        )
    )
    return new_beverage_quantity


@router.put(
    '/{order_id}/beverages',
    response_model=OrderBeverageQuantityBaseSchema,
    tags=['order'],
)
def update_beverage_of_order(
        order_id: uuid.UUID,
        beverage_quantity: OrderBeverageQuantityCreateSchema,
        db: Annotated[Session, Depends(get_db)],
):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        logging.error(
            'Beverage {} could not be updated because order {} does not exist.'.format(
                beverage_quantity.beverage_id,
                order_id,
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    # Check if new Quantity is valid
    if beverage_quantity.quantity <= 0:
        logging.error(
            'Beverage {} of order {} could not be updated, '
            'because the beverage quantity is <=0 .'.format(
                beverage_quantity.beverage_id,
                order_id,
            )
        )
        return Response(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)

    beverage_id = beverage_quantity.beverage_id
    order_beverage_quantity = order_crud.get_beverage_quantity_by_id(order_id, beverage_id, db)
    if not order_beverage_quantity:
        logging.error(
            'Beverage {} could not be updated because it is not part of order {}.'.format(
                beverage_id,
                order_id,
            )
        )
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)
    new_quantity = beverage_quantity.quantity
    old_quantity = order_beverage_quantity.quantity
    # Change Stock if enough is available: change Amount is Previous - New
    if not stock_beverage_crud.change_stock_of_beverage(beverage_id, old_quantity - new_quantity, db):
        logging.warning(
            'Beverage {} for order {} could not be updated because there is not enough stock available'.format(
                beverage_quantity.beverage_id,
                order_id,
            )
        )
        raise HTTPException(status_code=409, detail='Conflict')
    # Update
    new_order_beverage_quantity = order_crud.update_beverage_quantity_of_order(
        order_id, beverage_quantity.beverage_id, beverage_quantity.quantity, db)
    # Return updated OrderBeverageQuantity
    if new_order_beverage_quantity:
        logging.info(
            'Beverage {} for order {} was successfully updated '.format(
                beverage_id,
                order_id,
            )
        )
        return new_order_beverage_quantity
    else:
        logging.error(
            'Quantity of beverage {} in order {} could not be updated '
            'because the beverage is not assigned to this order'.format(
          beverage_id,
                order_id
            )
        )
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)


@router.delete(
    '/{order_id}/beverages', response_model=None, tags=['order'],
)
def delete_beverage_from_order(
        order_id: uuid.UUID,
        beverage_id: uuid.UUID,
        db: Annotated[Session, Depends(get_db)],
):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        logging.error(
            'Beverage {} could not be deleted from order {} because order does not exist.'.format(
                beverage_id,
                order_id,
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    order_beverage = order_crud.get_beverage_quantity_by_id(order_id, beverage_id, db)
    if not order_beverage:
        logging.error(
            'Beverage {} could not be deleted from order {}'
            ' because it is not part of order.'.format(
                beverage_id,
                order_id,
            )
        )
        raise HTTPException(status_code=404, detail=ITEM_NOT_FOUND)
    # Increase Stock by the quantity of the deleted order
    order_quantity = order_beverage.quantity
    stock_beverage_crud.change_stock_of_beverage(beverage_id, order_quantity, db)
    # Delete OrderBeverageQuantity
    order_crud.delete_beverage_from_order(order_id, beverage_id, db)
    logging.info(
        'Beverage {} was successfully deleted from order {}.'.format(
            beverage_id,
            order_id,
        )
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    '/{order_id}/price',
    status_code=status.HTTP_200_OK,
    response_model=OrderPriceSchema,
    tags=['order'],
)
def get_price_of_order(
        order_id: uuid.UUID,
        db: Annotated[Session, Depends(get_db)],
):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        logging.error(
            'Price could not be retrieved from order {} because order does not exist.'.format(
                order_id,
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    price = order_crud.get_price_of_order(order_id, db)

    return OrderPriceSchema(**{
        'price': price,
    })


@router.get('/{order_id}/user',
            status_code=status.HTTP_200_OK,
            response_model=UserSchema,
            tags=['order'],
            )
def get_user_of_order(
        order_id: uuid.UUID,
        db: Annotated[Session, Depends(get_db)],
):
    order = order_crud.get_order_by_id(order_id, db)
    if not order:
        logging.error(
            'User of the order {} could not be retrieved because order does not exist.'.format(
                order_id,
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    user = order.user
    return user


@router.put(
    '/{order_id}',
    response_model=None,
    tags=['order'],
)
def update_status_of_order(
        order_id: uuid.UUID,
        order_status: str,
        db: Annotated[Session, Depends(get_db)],
):
    order = order_crud.get_order_by_id(order_id, db)

    if not order:
        logging.error(
            'Status could not be updated because order {} does not exist.'.format(
                order_id,
            )
        )
        return Response(status_code=status.HTTP_404_NOT_FOUND)

    order_status = order_status.upper()

    if order_status not in OrderStatus.__members__:
        logging.error(
            'Status {} is not valid for order {}'.format(
                order_status,
                order_id,
            )
        )
        return Response(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)


    order_crud.update_order_status(order, OrderStatus(order_status), db)

    return Response(status_code=status.HTTP_204_NO_CONTENT)