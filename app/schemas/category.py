from pydantic import BaseModel


class CategoryResponse(BaseModel):
    id: int
    name: str
    description: str | None = None
    is_active: bool

    model_config = {"from_attributes": True}  

class CategoryCreate(BaseModel):
    name: str
    description: str | None = None

