from datetime import datetime


# ----- Prints a warning when a product reaches its low-stock threshold -----
def notify_low_stock(
    product_id: int,
    product_name: str,
    sku: str,
    current_stock: int,
    min_stock_level: int
):
    """
    Background task for low-stock notifications.
    """
    print("=" * 60)
    print("⚠ LOW STOCK WARNING!")
    print(f"Time: {datetime.now()}")
    print(f"Product: {product_name} (SKU: {sku})")
    print(f"Current stock: {current_stock}")
    print(f"Minimum stock level: {min_stock_level}")
    print("=" * 60)