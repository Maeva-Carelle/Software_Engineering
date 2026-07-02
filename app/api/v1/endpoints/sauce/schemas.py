import uuid
from enum import Enum

from pydantic import BaseModel, ConfigDict


class SpiceLevel(str, Enum):
    MILD = 'MILD'
    MEDIUM = 'MEDIUM'
    HOT = 'HOT'


class SauceBaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    price: float
    description: str
    stock: int
    spice_level: SpiceLevel


class SauceCreateSchema(SauceBaseSchema):
    pass


class SauceSchema(SauceBaseSchema):
    id: uuid.UUID


class SauceListItemSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    price: float
    description: str
    stock:int
    spice_level: SpiceLevel
