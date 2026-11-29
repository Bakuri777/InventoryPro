from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Literal


#-----Validates the data received when creating a stock movement------
class StockMovementCreate(BaseModel):
    product_id: int
    movement_type: Literal["in", "out", "adjustment"]
    quantity: int = Field(gt=0)
    reason: str | None = None


# -----Controls the data returned by the API-----
class StockMovementResponse(BaseModel):
    id: int
    product_id: int
    movement_type: str
    quantity: int
    previous_stock: int
    new_stock: int
    reason: str | None
    performed_by: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)