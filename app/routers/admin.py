from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database.database import get_db
from app.models.user import User
from app.models.product import Product
from app.models.stock_movement import StockMovement
from app.dependencies.auth import require_admin
from app.schemas.user import UserResponse
from pydantic import BaseModel
from datetime import datetime, timedelta


router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)

# ----- Get all users (Admin only) -----
@router.get("/users", response_model=list[UserResponse])
def get_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    # Retrieve all users from the database
    users = db.query(User).order_by(User.id.asc()).all()

    return users


# -----Validates the new role assigned to a user-----
class UserRoleUpdate(BaseModel):
    role: str

# Validates the user's active status
class UserStatusUpdate(BaseModel):
    is_active: bool

#----- Update a user's role (Admin only)-----
@router.patch("/users/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: int,
    role_data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    # Find the user
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

        # Prevent an admin from changing their own role
    if user.id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot change your own role"
        )

    # Validate the requested role
    if role_data.role not in ["staff", "manager", "admin"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid role"
        )

    # Update and save the role
    user.role = role_data.role
    db.commit()
    db.refresh(user)

    return user


# -----Activate or deactivate a user (Admin only)------
@router.patch("/users/{user_id}/status", response_model=UserResponse)
def update_user_status(
    user_id: int,
    status_data: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    # Find the user
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    # Prevent an admin from deactivating their own account
    if user.id == current_user.id and status_data.is_active is False:
        raise HTTPException(
            status_code=400,
            detail="You cannot deactivate your own account"
        )

    # Update and save the user's status
    user.is_active = status_data.is_active
    db.commit()
    db.refresh(user)

    return user

# -----Get inventory statistics (Admin only)-----
@router.get("/stats")
def get_admin_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    # Calculate today's and this week's starting times
    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=now.weekday())

    # Count all products
    total_products = db.query(func.count(Product.id)).scalar()

    # Count active products at or below their minimum stock level
    low_stock_products = db.query(func.count(Product.id)).filter(
        Product.is_active == True,
        Product.current_stock <= Product.min_stock_level
    ).scalar()

    # Count movements created today
    daily_movements = db.query(func.count(StockMovement.id)).filter(
        StockMovement.created_at >= today_start
    ).scalar()

    # Count movements created this week
    weekly_movements = db.query(func.count(StockMovement.id)).filter(
        StockMovement.created_at >= week_start
    ).scalar()

    # Find the five products with the highest total movement quantities
    most_moved_products = db.query(
        Product.id,
        Product.name,
        func.sum(StockMovement.quantity).label("total_quantity")
    ).join(
        StockMovement,
        Product.id == StockMovement.product_id
    ).group_by(
        Product.id,
        Product.name
    ).order_by(
        func.sum(StockMovement.quantity).desc()
    ).limit(5).all()

    return {
        "total_products": total_products,
        "low_stock_products": low_stock_products,
        "daily_movements": daily_movements,
        "weekly_movements": weekly_movements,
        "most_moved_products": [
            {
                "product_id": product.id,
                "product_name": product.name,
                "total_quantity": product.total_quantity
            }
            for product in most_moved_products
        ]
    }