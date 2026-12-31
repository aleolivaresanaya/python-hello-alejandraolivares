import csv
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(
    title="Inventory API",
    description="API for managing coffee shop supplies",
    version="1.0.0",
)

CSV_FILE = Path(__file__).resolve().parent.parent / "products.csv"
FIELDS = ["id", "name", "quantity", "unit"]


class ProductCreate(BaseModel):
    name: str = Field(min_length=1)
    quantity: float = Field(ge=0)
    unit: str = Field(min_length=1)


class StockUpdate(BaseModel):
    delta: float


def load_products():
    if not CSV_FILE.exists():
        return []

    with CSV_FILE.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        return [
            {
                "id": int(row["id"]),
                "name": row["name"],
                "quantity": float(row["quantity"]),
                "unit": row["unit"],
            }
            for row in reader
        ]


def save_products(products):
    with CSV_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(products)


@app.get("/inventory")
def get_inventory():
    return load_products()


@app.post("/inventory", status_code=201)
def create_product(product: ProductCreate):
    products = load_products()

    if not product.name.strip() or not product.unit.strip():
        raise HTTPException(
            status_code=400,
            detail="Name and unit cannot be empty",
        )

    for existing in products:
        if existing["name"].lower() == product.name.strip().lower():
            raise HTTPException(
                status_code=409,
                detail="Product already exists",
            )

    new_id = max(
        (item["id"] for item in products),
        default=0,
    ) + 1

    new_product = {
        "id": new_id,
        "name": product.name.strip(),
        "quantity": product.quantity,
        "unit": product.unit.strip(),
    }

    products.append(new_product)
    save_products(products)

    return new_product


@app.patch("/inventory/{product_id}")
def update_stock(product_id: int, update: StockUpdate):
    products = load_products()

    for product in products:
        if product["id"] == product_id:
            new_quantity = product["quantity"] + update.delta

            if new_quantity < 0:
                raise HTTPException(
                    status_code=400,
                    detail="Insufficient stock",
                )

            product["quantity"] = new_quantity
            save_products(products)

            return product

    raise HTTPException(
        status_code=404,
        detail="Product not found",
    )


@app.get("/inventory/alerts")
def get_alerts(threshold: float = Query(default=10, ge=0)):
    products = load_products()

    return [
        product
        for product in products
        if product["quantity"] < threshold
    ]