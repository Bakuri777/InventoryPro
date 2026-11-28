from fastapi import FastAPI
from app.routers.auth import router as auth_router
from fastapi.middleware.cors import CORSMiddleware
from app.routers.categories import router as categories_router

app = FastAPI(
    title = "InventoryPro",
    description = "Inventory Management System API",
    version = "1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
def root():
        return {"message" : "Welcome to InventoryPro!"}

app.include_router(auth_router)
app.include_router(categories_router)