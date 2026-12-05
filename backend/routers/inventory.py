"""Inventory, materials, orders, and stock history API routes."""

from __future__ import annotations

import copy
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from auth_service import AuthDatabaseError, AuthorizationError, list_stock_history
from backend.security import require_active_user, require_admin_user
from backend.store import (
    CUSTOMERS,
    PRODUCT_CATEGORIES,
    PURCHASES,
    SUPPLIERS,
    load_inventory_state,
    sanitize_for_role,
    save_inventory_state,
)

router = APIRouter(prefix="/api", tags=["inventory"])


class ProductPayload(BaseModel):
    name: str
    sku: str
    category: str
    packing: str = "25/100"
    price: float = Field(ge=0)
    cost: float = Field(ge=0)
    stock: int = Field(ge=0)
    min: int = Field(ge=0)


class MaterialPayload(BaseModel):
    name: str
    sku: str
    supplier: str
    unit: str
    stock: int = Field(ge=0)
    cost: float = Field(ge=0)
    reorder: int = Field(ge=0)


class OrderPayload(BaseModel):
    customer: str
    date: str
    items: int = Field(ge=1)
    amount: float = Field(ge=0)
    status: str


def _notifications(data: dict[str, Any]) -> list[dict[str, str]]:
    low_materials = [m for m in data.get("materials", []) if m["stock"] <= m["reorder"]]
    low_products = [p for p in data.get("products", []) if p["stock"] <= p["min"]]
    return [
        {
            "title": "Low stock alert",
            "detail": f"{len(low_materials) + len(low_products)} items are at or below reorder level",
        },
        {
            "title": "Production shortage",
            "detail": "Review material availability before starting production",
        },
        {
            "title": "Purchase received",
            "detail": "PO-1006 has been marked as received",
        },
        {
            "title": "Pending order",
            "detail": "SO-2024-1048 is awaiting confirmation",
        },
    ]


@router.get("/bootstrap")
def bootstrap(user: dict = Depends(require_active_user)):
    data, version, mode = load_inventory_state()
    role = str(user.get("role", "employee")).lower()
    safe_data = sanitize_for_role(data, role)
    return {
        "mode": mode,
        "version": version,
        "products": safe_data["products"],
        "materials": safe_data["materials"],
        "orders": safe_data["orders"],
        "expenses": safe_data["expenses"],
        "categories": PRODUCT_CATEGORIES,
        "suppliers": SUPPLIERS if role == "admin" else [],
        "customers": CUSTOMERS if role == "admin" else [],
        "purchases": PURCHASES if role == "admin" else [],
        "notifications": _notifications(data),
    }


@router.post("/products", status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductPayload,
    user: dict = Depends(require_admin_user),
):
    name = payload.name.strip()
    sku = payload.sku.strip()
    if not name or not sku:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter a product name and item code.",
        )

    data, version, _ = load_inventory_state()
    before = copy.deepcopy(data)
    products = data["products"]
    if any(item["sku"].casefold() == sku.casefold() for item in products):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That item code is already in use.",
        )

    new_product = {
        "id": max([int(item["id"]) for item in products] + [0]) + 1,
        "name": name,
        "sku": sku,
        "category": payload.category,
        "packing": payload.packing.strip(),
        "price": payload.price,
        "cost": payload.cost,
        "stock": payload.stock,
        "min": payload.min,
        "status": "Low Stock" if payload.stock <= payload.min else "In Stock",
    }
    products.append(new_product)
    new_version = save_inventory_state(data, version, user["id"], before)
    return {"product": new_product, "version": new_version}


@router.put("/products/{product_id}")
def update_product(
    product_id: int,
    payload: ProductPayload,
    user: dict = Depends(require_admin_user),
):
    name = payload.name.strip()
    sku = payload.sku.strip()
    if not name or not sku:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter a product name and item code.",
        )

    data, version, _ = load_inventory_state()
    before = copy.deepcopy(data)
    products = data["products"]
    product = next((item for item in products if int(item["id"]) == product_id), None)
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")

    if any(
        int(item["id"]) != product_id and item["sku"].casefold() == sku.casefold()
        for item in products
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That item code is already in use.",
        )

    product.update(
        {
            "name": name,
            "sku": sku,
            "category": payload.category,
            "packing": payload.packing.strip(),
            "price": payload.price,
            "cost": payload.cost,
            "stock": payload.stock,
            "min": payload.min,
            "status": "Low Stock" if payload.stock <= payload.min else "In Stock",
        }
    )
    new_version = save_inventory_state(data, version, user["id"], before)
    return {"product": product, "version": new_version}


@router.delete("/products/{product_id}")
def delete_product(
    product_id: int,
    user: dict = Depends(require_admin_user),
):
    data, version, _ = load_inventory_state()
    before = copy.deepcopy(data)
    products = data["products"]
    remaining = [item for item in products if int(item["id"]) != product_id]
    if len(remaining) == len(products):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found.")
    data["products"] = remaining
    new_version = save_inventory_state(data, version, user["id"], before)
    return {"ok": True, "version": new_version}


@router.post("/materials", status_code=status.HTTP_201_CREATED)
def create_material(
    payload: MaterialPayload,
    user: dict = Depends(require_admin_user),
):
    name = payload.name.strip()
    sku = payload.sku.strip()
    if not name or not sku:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter a material name and SKU.",
        )

    data, version, _ = load_inventory_state()
    before = copy.deepcopy(data)
    materials = data["materials"]
    if any(item["sku"].casefold() == sku.casefold() for item in materials):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That SKU is already in use.",
        )

    new_material = {
        "id": max([int(item["id"]) for item in materials] + [0]) + 1,
        "name": name,
        "sku": sku,
        "unit": payload.unit,
        "stock": payload.stock,
        "cost": payload.cost,
        "reorder": payload.reorder,
        "supplier": payload.supplier,
    }
    materials.append(new_material)
    new_version = save_inventory_state(data, version, user["id"], before)
    return {"material": new_material, "version": new_version}


@router.put("/materials/{material_id}")
def update_material(
    material_id: int,
    payload: MaterialPayload,
    user: dict = Depends(require_admin_user),
):
    name = payload.name.strip()
    sku = payload.sku.strip()
    if not name or not sku:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter a material name and SKU.",
        )

    data, version, _ = load_inventory_state()
    before = copy.deepcopy(data)
    materials = data["materials"]
    material = next((item for item in materials if int(item["id"]) == material_id), None)
    if not material:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found.")

    if any(
        int(item["id"]) != material_id and item["sku"].casefold() == sku.casefold()
        for item in materials
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That SKU is already in use.",
        )

    material.update(
        {
            "name": name,
            "sku": sku,
            "unit": payload.unit,
            "stock": payload.stock,
            "cost": payload.cost,
            "reorder": payload.reorder,
            "supplier": payload.supplier,
        }
    )
    new_version = save_inventory_state(data, version, user["id"], before)
    return {"material": material, "version": new_version}


@router.delete("/materials/{material_id}")
def delete_material(
    material_id: int,
    user: dict = Depends(require_admin_user),
):
    data, version, _ = load_inventory_state()
    before = copy.deepcopy(data)
    materials = data["materials"]
    remaining = [item for item in materials if int(item["id"]) != material_id]
    if len(remaining) == len(materials):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Material not found.")
    data["materials"] = remaining
    new_version = save_inventory_state(data, version, user["id"], before)
    return {"ok": True, "version": new_version}


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderPayload,
    user: dict = Depends(require_admin_user),
):
    customer = payload.customer.strip()
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter a customer name.",
        )

    data, version, _ = load_inventory_state()
    before = copy.deepcopy(data)
    orders = data["orders"]
    number = (
        max(
            [
                int(str(item["id"]).rsplit("-", 1)[-1])
                for item in orders
                if str(item["id"]).rsplit("-", 1)[-1].isdigit()
            ]
            + [1045]
        )
        + 1
    )
    new_order = {
        "id": f"SO-2024-{number}",
        "customer": customer,
        "date": payload.date,
        "amount": payload.amount,
        "status": payload.status,
        "items": payload.items,
    }
    orders.insert(0, new_order)
    new_version = save_inventory_state(data, version, user["id"], before)
    return {"order": new_order, "version": new_version}


@router.put("/orders/{order_id}")
def update_order(
    order_id: str,
    payload: OrderPayload,
    user: dict = Depends(require_admin_user),
):
    customer = payload.customer.strip()
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Enter a customer name.",
        )

    data, version, _ = load_inventory_state()
    before = copy.deepcopy(data)
    orders = data["orders"]
    order = next((item for item in orders if str(item["id"]) == order_id), None)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    order.update(
        {
            "customer": customer,
            "date": payload.date,
            "items": payload.items,
            "amount": payload.amount,
            "status": payload.status,
        }
    )
    new_version = save_inventory_state(data, version, user["id"], before)
    return {"order": order, "version": new_version}


@router.delete("/orders/{order_id}")
def delete_order(
    order_id: str,
    user: dict = Depends(require_admin_user),
):
    data, version, _ = load_inventory_state()
    before = copy.deepcopy(data)
    orders = data["orders"]
    remaining = [item for item in orders if str(item["id"]) != order_id]
    if len(remaining) == len(orders):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    data["orders"] = remaining
    new_version = save_inventory_state(data, version, user["id"], before)
    return {"ok": True, "version": new_version}


@router.get("/stock-history")
def stock_history(
    limit: int = Query(default=250, ge=1, le=500),
    user: dict = Depends(require_active_user),
):
    try:
        items = list_stock_history(user["id"], limit=limit)
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    return {"items": items}
