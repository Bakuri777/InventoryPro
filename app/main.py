from fastapi import FastAPI
from app.routers.auth import router as auth_router
from fastapi.middleware.cors import CORSMiddleware
from app.routers.categories import router as categories_router
from app.routers.products import router as products_router

# -----Create the FastAPI application-----
app = FastAPI(
    title = "InventoryPro",
    description = "Inventory Management System API",
    version = "1.0.0"
)

# -----Add CORS middleware to control which external origins can access the API-----
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)

# -----Root endpoint — welcome message when visiting-----
@app.get("/")
def root():
        return {"message" : "Welcome to InventoryPro!"}


# ------Registers the authentication routes-----
app.include_router(auth_router)
# ------Registers the category management routes------
app.include_router(categories_router)
# -----Registers the product management routes------
app.include_router(products_router)