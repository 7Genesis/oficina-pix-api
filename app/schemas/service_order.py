import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ServiceOrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    customer_name: str = Field(
        min_length=3, max_length=120, examples=["Maria Exemplo"]
    )
    vehicle_plate: str = Field(
        pattern=r"^[A-Z]{3}[0-9][A-Z0-9][0-9]{2}$", examples=["ABC1D23"]
    )
    description: str = Field(
        min_length=3, max_length=500, examples=["Troca de óleo e filtros"]
    )
    amount: Decimal = Field(
        gt=0, max_digits=10, decimal_places=2, examples=["150.00"]
    )

    @field_validator("vehicle_plate", mode="before")
    @classmethod
    def normalize_plate(cls, value: object) -> object:
        if isinstance(value, str):
            return value.replace("-", "").strip().upper()
        return value


class ServiceOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    customer_name: str
    vehicle_plate: str
    description: str
    amount: Decimal
    created_at: datetime