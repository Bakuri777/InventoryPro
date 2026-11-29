from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from sqlalchemy.orm import Session
from datetime import datetime

from app.database.database import get_db
from app.models.stock_movement import StockMovement
from app.models.product import Product
from app.models.user import User
from app.schemas.stock_movement import (
    StockMovementCreate,
    StockMovementResponse
)
from app.dependencies.auth import (
    get_current_active_user,
    require_staff_or_above
)

from app.services.notification_service import notify_low_stock

# -----Creates the router and groups all endpoints under /movements-----
router = APIRouter(
    prefix="/movements",
    tags=["Stock Movements"]
)

# ----- Get stock movement history with filters and pagination -----
@router.get("/", response_model=list[StockMovementResponse])
def get_movements(
    product_id: int | None = None,
    movement_type: str | None = None,
    performed_by: int | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Start with all stock movements
    query = db.query(StockMovement)

    # Apply filters only when the user provides them
    if product_id is not None:
        query = query.filter(StockMovement.product_id == product_id)

    if movement_type is not None:
        query = query.filter(StockMovement.movement_type == movement_type)

    if performed_by is not None:
        query = query.filter(StockMovement.performed_by == performed_by)

    if date_from is not None:
        query = query.filter(StockMovement.created_at >= date_from)

    if date_to is not None:
        query = query.filter(StockMovement.created_at <= date_to)

    # Show newest movements first and apply pagination
    movements = query.order_by(
        StockMovement.created_at.desc()
    ).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    return movements

# ----- Get one stock movement by its ID. movement_id identifies the movement record, not the product. -----
@router.get("/{movement_id}", response_model=StockMovementResponse)
def get_movement(
    movement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Find the movement in the database
    movement = db.query(StockMovement).filter(
        StockMovement.id == movement_id
    ).first()

    # Return 404 if the movement does not exist
    if not movement:
        raise HTTPException(
            status_code=404,
            detail="Stock movement not found"
        )

    return movement


# ----- Create a stock movement and update product stock -----
@router.post(
    "/",
    response_model=StockMovementResponse,
    status_code=status.HTTP_201_CREATED
)
def create_movement(
    movement_data: StockMovementCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_staff_or_above)
):
    # Find the product and check that it is active
    product = db.query(Product).filter(
        Product.id == movement_data.product_id,
        Product.is_active == True
    ).first()

    if not product:
        raise HTTPException(
            status_code=404,
            detail="Product not found or inactive"
        )

    # Save the product's current stock before calculating the movement
    previous_stock = product.current_stock

    # Calculate the new stock according to the movement type
    if movement_data.movement_type == "in":
        new_stock = previous_stock + movement_data.quantity

    elif movement_data.movement_type == "out":
        new_stock = previous_stock - movement_data.quantity

        if new_stock < 0:
            raise HTTPException(
                status_code=400,
                detail="Insufficient stock"
            )

    elif movement_data.movement_type == "adjustment":
        new_stock = movement_data.quantity

    else:
        raise HTTPException(
            status_code=400,
            detail="Invalid movement type"
        )

    # Create the movement record
    new_movement = StockMovement(
        product_id=product.id,
        movement_type=movement_data.movement_type,
        quantity=movement_data.quantity,
        previous_stock=previous_stock,
        new_stock=new_stock,
        reason=movement_data.reason,
        performed_by=current_user.id
    )

    try:
        # Update the product and save both changes in one transaction
        product.current_stock = new_stock
        db.add(new_movement)
        db.commit()
        db.refresh(new_movement)

    except Exception:
        db.rollback()
        raise

        # ----- Schedule a warning if stock is at or below the minimum level -----
    if product.current_stock <= product.min_stock_level:
        background_tasks.add_task(
            notify_low_stock,
            product_id=product.id,
            product_name=product.name,
            sku=product.sku,
            current_stock=product.current_stock,
            min_stock_level=product.min_stock_level
        )

    return new_movement

