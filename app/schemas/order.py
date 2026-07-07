from pydantic import BaseModel, ConfigDict, Field


class OrderLine(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    customer: str = Field(min_length=1, max_length=160)
    lines: list[OrderLine] = Field(min_length=1)


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    quantity: int
    unit_price: float


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer: str
    status: str
    total: float
    items: list[OrderItemOut]
