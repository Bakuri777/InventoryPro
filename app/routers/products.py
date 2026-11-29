from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
# -----or_ : search by product name or SKU; asc,desc: sorting-----
from sqlalchemy import or_, asc, desc
from decimal import Decimal

from app.database.database import get_db
from app.models.product import Product
from app.models.category import Category
from app.models.stock_movement import StockMovement
from app.models.user import User
from app.schemas.product import ProductCreate, ProductUpdate, ProductResponse
from app.dependencies.auth import (
    get_current_active_user,
    require_manager_or_above,
    require_admin
)

from app.schemas.product import ProductCreate, ProductUpdate, ProductResponse
from app.schemas.stock_movement import StockMovementResponse


router = APIRouter(
    prefix="/products",
    tags=["Products"]
)

# -----List products-----
@router.get("/", response_model=list[ProductResponse])
def get_products(
    search: str | None = None,
    category_id: int | None = None,
    low_stock: bool = False,
    is_active: bool | None = True,
    page: int = 1,
    page_size: int = 10,
    sort_by: str = "created_at",
    order: str = "asc",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    query = db.query(Product)

    if search:
        query = query.filter(
            or_(
                Product.name.ilike(f"%{search}%"),
                Product.sku.ilike(f"%{search}%")
            )
        )

    if category_id is not None:
        query = query.filter(Product.category_id == category_id)

    if low_stock:
        query = query.filter(
            Product.current_stock <= Product.min_stock_level
        )

    if is_active is not None:
        query = query.filter(Product.is_active == is_active)

    sort_columns = {
        "name": Product.name,
        "current_stock": Product.current_stock,
        "created_at": Product.created_at
    }

    if sort_by not in sort_columns:
        raise HTTPException(
            status_code=400,
            detail="Invalid sort_by field"
        )

    if order not in ["asc", "desc"]:
        raise HTTPException(
            status_code=400,
            detail="Order must be asc or desc"
        )

    sort_column = sort_columns[sort_by]

    query = query.order_by(
        asc(sort_column) if order == "asc" else desc(sort_column)
    )

    products = query.offset((page - 1) * page_size).limit(page_size).all()

    return products


# search: searches product name or SKU.
# category_id: filters by category.
# low_stock: finds products where current stock is at or below minimum stock.
# is_active: filters active/inactive products.
# page and page_size: pagination.
# sort_by and order: sorting.

# -----Find product by SKU : Stock Keeping Unit: a unique code identifying a product-----
@router.get("/sku/{sku}", response_model=ProductResponse)
def get_product_by_sku(
    sku: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    product = db.query(Product).filter(
        Product.sku == sku,
        Product.is_active == True
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product

# -----Get products with low stock; Finds products whose current stock is at or below their minimum stock level-----
@router.get("/low-stock", response_model=list[ProductResponse])
def get_low_stock_products(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    products = db.query(Product).filter(
        Product.current_stock <= Product.min_stock_level,
        Product.is_active == True
    ).all()

    return products


# -----Get one product-----
@router.get("/{product_id}", response_model=ProductResponse)
def get_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    product = db.query(Product).filter(
        Product.id == product_id,
        Product.is_active == True
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product

# ----- Get movement history for a specific product -----
@router.get(
    "/{product_id}/movements",
    response_model=list[StockMovementResponse]
)
def get_product_movements(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Check that the product exists
    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    # Retrieve all movements belonging to this product
    movements = db.query(StockMovement).filter(
        StockMovement.product_id == product_id
    ).order_by(
        StockMovement.created_at.desc()
    ).all()

    return movements


# -----Create product-----
@router.post(
    "/",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED
)
def create_product(
    product_data: ProductCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above)
):
    existing_product = db.query(Product).filter(
        Product.sku == product_data.sku
    ).first()

    if existing_product:
        raise HTTPException(
            status_code=400,
            detail="Product SKU already exists"
        )

    category = db.query(Category).filter(
        Category.id == product_data.category_id,
        Category.is_active == True
    ).first()

    if not category:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    new_product = Product(
        name=product_data.name,
        sku=product_data.sku,
        description=product_data.description,
        category_id=product_data.category_id,
        unit=product_data.unit,
        current_stock=product_data.current_stock,
        min_stock_level=product_data.min_stock_level,
        price=product_data.price
    )

    db.add(new_product)
    db.flush()
# -----db.flush() sends the new product to the database within the current transaction so it gets an ID. 
#     We then use that ID for the movement. Both records are committed together.-----

    if product_data.current_stock > 0:
        initial_movement = StockMovement(
            product_id=new_product.id,
            movement_type="in",
            quantity=product_data.current_stock,
            previous_stock=0,
            new_stock=product_data.current_stock,
            reason="Initial stock",
            performed_by=current_user.id
        )
        db.add(initial_movement)

    db.commit()
    db.refresh(new_product)

    return new_product


# -----Update product-----
@router.put("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    product_data: ProductUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_manager_or_above)
):
    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    update_data = product_data.model_dump(exclude_unset=True)

    # -----model_dump(exclude_unset=True) gives us only the fields the client actually sent-----

    if "sku" in update_data:
        existing_product = db.query(Product).filter(
            Product.sku == update_data["sku"],
            Product.id != product_id
        ).first()

        if existing_product:
            raise HTTPException(
                status_code=400,
                detail="Product SKU already exists"
            )

    if "category_id" in update_data:
        category = db.query(Category).filter(
            Category.id == update_data["category_id"],
            Category.is_active == True
        ).first()

        if not category:
            raise HTTPException(
                status_code=404,
                detail="Category not found"
            )

    for field, value in update_data.items():
        setattr(product, field, value)

        # -----setattr(product, field, value) dynamically updates each submitted field-----

    db.commit()
    db.refresh(product)

    return product

# -----DELETE product — Admin only. Soft delete------
@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    product.is_active = False

    # -----saves the change-----
    db.commit()

    return None


