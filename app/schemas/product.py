from pydantic import BaseModel, ConfigDict, Field
from decimal import Decimal
from datetime import datetime

# -----validates data when creating a product-----
class ProductCreate(BaseModel):
    name: str = Field(max_length=200)
    sku: str = Field(max_length=50)
    description: str | None = None
    category_id: int
    unit: str = Field(max_length=20)
    current_stock: int = Field(default=0, ge=0)
    min_stock_level: int = Field(default=5, ge=0)
    price: Decimal | None = Field(default=None, ge=0)

# -----validates changes to an existing product-----
class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=200)
    sku: str | None = Field(default=None, max_length=50)
    description: str | None = None
    category_id: int | None = None
    unit: str | None = Field(default=None, max_length=20)
    min_stock_level: int | None = Field(default=None, ge=0)
    price: Decimal | None = Field(default=None, ge=0)
    
# -----controls what the API returns-----
class ProductResponse(BaseModel):
    id: int
    name: str
    sku: str
    description: str | None
    category_id: int
    unit: str
    current_stock: int
    min_stock_level: int
    price: Decimal | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

