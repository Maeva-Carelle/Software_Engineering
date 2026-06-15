from sqlalchemy.orm import Session
import logging
from app.database.models import PizzaType



logger = logging.getLogger(__name__)

def ingredients_are_available(pizza_type: PizzaType):
    if pizza_type.dough.stock == 0:
        logger.info("Teig nicht verfügbar für Pizza '%s' (dough: %s)",
                    pizza_type.name, pizza_type.dough.name)
        return False

    for topping_quantity in pizza_type.toppings:
        if topping_quantity.topping.stock < topping_quantity.quantity:
            logger.info(
                "Topping nicht verfügbar für Pizza '%s': %s (benötigt: %d, vorrätig: %d)",
                pizza_type.name,
                topping_quantity.topping.name,
                topping_quantity.quantity,
                topping_quantity.topping.stock,
            )
            return False

    return True


def reduce_stock_of_ingredients(pizza_type: PizzaType, db: Session):
    pizza_type.dough.stock -= 1
    for topping_quantity in pizza_type.toppings:
        topping_quantity.topping.stock -= topping_quantity.quantity

    db.commit()


def increase_stock_of_ingredients(pizza_type: PizzaType, db: Session):
    pizza_type.dough.stock += 1
    logger.info("Teigbestand erhöht für Pizza '%s': %s (+1, neu: %d)",
                pizza_type.name, pizza_type.dough.name, pizza_type.dough.stock)

    for topping_quantity in pizza_type.toppings:
        topping_quantity.topping.stock += topping_quantity.quantity
        logger.info(
            "Toppingbestand erhöht für Pizza '%s': %s (+%d, neu: %d)",
            pizza_type.name,
            topping_quantity.topping.name,
            topping_quantity.quantity,
            topping_quantity.topping.stock,
        )

    db.commit()
