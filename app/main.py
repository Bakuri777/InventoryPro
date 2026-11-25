from fastapi import FastAPI

app = FastAPI(
    title = "InventoryPro",
    description = "Inventory Management System API",
    version = "1.0.0"
)

@app.get("/")
def root():
        return {"message" : "Welcome to InventoryPro!"}

