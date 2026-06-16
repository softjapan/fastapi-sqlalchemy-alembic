from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ItemBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, examples=["Widget"])
    description: str | None = Field(None, examples=["A useful widget"])
    location: str | None = Field(None, max_length=255, examples=["Tokyo"])
    price: Decimal = Field(..., gt=0, examples=["9.99"])

    @field_validator("price")
    @classmethod
    def normalize_price(cls, v: Decimal) -> Decimal:
        return v.quantize(Decimal("0.01"))


class ItemCreate(ItemBase):
    pass


class ItemUpdate(ItemBase):
    pass


class ItemPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    location: str | None = Field(None, max_length=255)
    price: Decimal | None = Field(None, gt=0)

    @field_validator("price")
    @classmethod
    def normalize_price(cls, v: Decimal | None) -> Decimal | None:
        if v is not None:
            return v.quantize(Decimal("0.01"))
        return v


class ItemResponse(ItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
