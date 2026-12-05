"""Inventory persistence and domain constants for the FastAPI backend."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status

from cloud_services import CloudStoreError, ConcurrentUpdateError, load_cloud_state
from deployment_config import DeploymentConfigurationError, load_runtime_configuration
from inventory_persistence import (
    InventoryPersistenceError,
    load_local_inventory_state,
    save_inventory_and_audit,
)

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "backend" / "inventory_data.json"

PRODUCT_CATEGORIES = [
    "PT & CU Wire/440V - Fans & Motors",
    "PT/440V Wire - Motors",
    "AL/440V Wire - Motors",
    "Submersible Pumps 440V Cu Wire",
    "Motor Start 250V PP Cu Wire",
]

SUPPLIERS = ["A.B.S. Enterprises", "Simcon Components"]

CUSTOMERS = [
    "Urban Outfitters",
    "Makers & Co.",
    "Bluebird Fashion",
    "Northstar Retail",
]

PURCHASES = [
    {
        "po_number": "PO-1008",
        "supplier": "A.B.S. Enterprises",
        "date": "Nov 18, 2026",
        "amount": 62000,
        "delivery": "Nov 22",
        "status": "Ordered",
    },
    {
        "po_number": "PO-1007",
        "supplier": "Simcon Components",
        "date": "Nov 15, 2026",
        "amount": 28500,
        "delivery": "Nov 19",
        "status": "Partially Received",
    },
    {
        "po_number": "PO-1006",
        "supplier": "A.B.S. Enterprises",
        "date": "Nov 12, 2026",
        "amount": 18900,
        "delivery": "Nov 16",
        "status": "Received",
    },
]


def build_products() -> list[dict[str, Any]]:
    rows = [
        ("Fan Capacitor 2.5 MFD (28X52)", "QHPCWC6002X5", PRODUCT_CATEGORIES[0], "60/600", 28, 20, 248, 40),
        ("Fan Capacitor 3.15 MFD (28X52)", "QHPCWC6003X1", PRODUCT_CATEGORIES[0], "60/600", 32, 23, 186, 30),
        ("Fan Capacitor 4.0 MFD (28X52)", "QHPCWC6004X0", PRODUCT_CATEGORIES[0], "60/600", 36, 26, 24, 35),
        ("Fan Capacitor 5.0 MFD (30X57)", "QHPPWS6005X0", PRODUCT_CATEGORIES[0], "50/300", 44, 32, 92, 25),
        ("Fan Capacitor 6.0 MFD (30X57)", "QHPPWS6006X0", PRODUCT_CATEGORIES[0], "50/300", 52, 38, 164, 30),
        ("Fan Capacitor 8.0 MFD (30X57)", "QHPPWS6008X0", PRODUCT_CATEGORIES[0], "50/300", 64, 46, 108, 25),
        ("Fan Capacitor 10 MFD (30X57)", "QHPPWS6010X0", PRODUCT_CATEGORIES[0], "50/300", 76, 55, 74, 20),
        ("Fan Capacitor 12.5 MFD (35X57)", "QHPPWS6012X5", PRODUCT_CATEGORIES[0], "50/300", 90, 65, 18, 20),
        ("Fan Capacitor 15 MFD (35X57)", "QHPPWS6015X0", PRODUCT_CATEGORIES[0], "50/300", 100, 100, 58, 20),
        ("Fan Capacitor 20 MFD (35X57)", "QHPPWS6020X0", PRODUCT_CATEGORIES[0], "50/300", 120, 86, 42, 15),
        ("Fan Capacitor 22.5 MFD (40X70)", "QHPPWC6022X5", PRODUCT_CATEGORIES[0], "25/150", 135, 97, 36, 15),
        ("Fan Capacitor 30 MFD (40X94)", "QHPPWC6030X0", PRODUCT_CATEGORIES[0], "25/125", 160, 115, 28, 12),
        ("Fan Capacitor 40 MFD (45X94)", "QHPPWC6035X0", PRODUCT_CATEGORIES[0], "25/100", 200, 144, 16, 10),
        ("Motor Capacitor 25 MFD (40X94)", "QHPPWC6025X0", PRODUCT_CATEGORIES[1], "25/100", 140, 101, 96, 20),
        ("Motor Capacitor 36 MFD (45X94)", "QHPPWC6036X0", PRODUCT_CATEGORIES[1], "25/100", 180, 130, 55, 15),
        ("Motor Capacitor 45 MFD (50X94)", "QHPPWC6045X0", PRODUCT_CATEGORIES[1], "25/100", 220, 158, 44, 15),
        ("Motor Capacitor 50 MFD (50X94)", "QHPPWC6050X0", PRODUCT_CATEGORIES[1], "25/100", 240, 173, 62, 15),
        ("Motor Capacitor 36 MFD (45X94)", "QHLEWC6036X0", PRODUCT_CATEGORIES[2], "25/100", 290, 209, 48, 15),
        ("Motor Capacitor 50 MFD (50X94)", "QHLEWC6050X0", PRODUCT_CATEGORIES[2], "25/100", 410, 295, 32, 10),
        ("Motor Capacitor 72 MFD (50X143)", "QHLEWC6072X0", PRODUCT_CATEGORIES[2], "25/100", 541, 389, 20, 8),
        ("Submersible Capacitor 25 MFD (35X94)", "QHPCWS5025X0", PRODUCT_CATEGORIES[3], "25/150", 105, 76, 120, 25),
        ("Submersible Capacitor 36 MFD (35X94)", "QHPCWS5036X0", PRODUCT_CATEGORIES[3], "25/150", 120, 86, 88, 20),
        ("Submersible Capacitor 45 MFD (40X94)", "QHPCWS5045X0", PRODUCT_CATEGORIES[3], "25/125", 150, 108, 64, 20),
        ("Submersible Capacitor 50 MFD (45X94)", "QHPCWS5050X0", PRODUCT_CATEGORIES[3], "25/100", 160, 144, 30, 15),
        ("Submersible Capacitor 60 MFD (45X94)", "QHPCWS5060X0", PRODUCT_CATEGORIES[3], "25/100", 200, 166, 42, 15),
        ("Submersible Capacitor 72 MFD (50X94)", "QHPCWS5072X0", PRODUCT_CATEGORIES[3], "25/100", 230, 202, 28, 12),
        ("Motor Start Capacitor 80/100 (60 MFD) (40X94)", "QHGPWS5060X0", PRODUCT_CATEGORIES[4], "25/150", 245, 176, 72, 20),
        ("Motor Start Capacitor 100/120 (75 MFD) (40X94)", "QHGPWS5075X0", PRODUCT_CATEGORIES[4], "25/150", 335, 241, 54, 15),
        ("Motor Start Capacitor 120/150 (90 MFD) (45X94)", "QHGPWS5090X0", PRODUCT_CATEGORIES[4], "25/100", 415, 299, 38, 12),
        ("Motor Start Capacitor 150/200 (105 MFD) (50X94)", "QHGPWS5105X0", PRODUCT_CATEGORIES[4], "25/100", 440, 317, 28, 10),
        ("Motor Start Capacitor 200/250 (120 MFD) (50X94)", "QHGPWS5120X0", PRODUCT_CATEGORIES[4], "25/100", 480, 346, 22, 10),
    ]
    return [
        {
            "id": index,
            "name": name,
            "sku": sku,
            "category": category,
            "packing": packing,
            "price": price,
            "cost": cost,
            "stock": stock,
            "min": minimum,
            "status": "Low Stock" if stock <= minimum else "In Stock",
        }
        for index, (name, sku, category, packing, price, cost, stock, minimum)
        in enumerate(rows, start=1)
    ]


def initial_state() -> dict[str, Any]:
    return {
        "products": build_products(),
        "materials": [
            {"id": 1, "name": "Metallized Polypropylene Film", "sku": "RM-MPF-001", "unit": "roll", "stock": 520, "cost": 310, "reorder": 100, "supplier": "Simcon Components"},
            {"id": 2, "name": "PT / CU Lead Wire", "sku": "RM-WIRE-002", "unit": "roll", "stock": 340, "cost": 95, "reorder": 80, "supplier": "A.B.S. Enterprises"},
            {"id": 3, "name": "Aluminium Motor Housing", "sku": "RM-HSG-003", "unit": "pcs", "stock": 480, "cost": 18, "reorder": 120, "supplier": "A.B.S. Enterprises"},
            {"id": 4, "name": "Resin Sealant", "sku": "RM-RSN-004", "unit": "litre", "stock": 76, "cost": 240, "reorder": 100, "supplier": "Simcon Components"},
            {"id": 5, "name": "Printed Product Label", "sku": "RM-LBL-005", "unit": "pcs", "stock": 410, "cost": 28, "reorder": 100, "supplier": "Simcon Components"},
        ],
        "orders": [
            {"id": "SO-2024-1048", "customer": "Urban Outfitters", "date": "Nov 18, 2026", "amount": 48200, "status": "Processing", "items": 38},
            {"id": "SO-2024-1047", "customer": "Makers & Co.", "date": "Nov 17, 2026", "amount": 28600, "status": "Shipped", "items": 22},
            {"id": "SO-2024-1046", "customer": "Bluebird Fashion", "date": "Nov 16, 2026", "amount": 19450, "status": "Delivered", "items": 16},
        ],
        "expenses": [],
    }


def load_inventory_state() -> tuple[dict[str, Any], int | None, str]:
    """Load current inventory state, version, and storage mode."""
    try:
        configuration = load_runtime_configuration()
    except DeploymentConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

    try:
        if configuration.mode == "cloud":
            if not configuration.supabase_url or not configuration.service_role_key:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Cloud mode requires Supabase URL and service-role key configuration.",
                )
            data, version = load_cloud_state(
                configuration.supabase_url,
                configuration.service_role_key,
                initial_state(),
            )
            return data, version, "cloud"

        data, version = load_local_inventory_state(DATA_FILE, initial_state)
        return data, version, "local"
    except (CloudStoreError, InventoryPersistenceError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


def save_inventory_state(
    data: dict[str, Any],
    expected_version: int | None,
    actor_id: int | str,
    before_snapshot: dict[str, Any],
) -> int:
    """Persist inventory changes and audit events atomically."""
    try:
        return save_inventory_and_audit(data, expected_version, actor_id, before_snapshot)
    except ConcurrentUpdateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another session saved changes first. Refresh and retry your change.",
        ) from exc
    except (CloudStoreError, InventoryPersistenceError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


def sanitize_for_role(data: dict[str, Any], role: str) -> dict[str, Any]:
    """Strip financial and admin-only fields for non-admin roles."""
    if str(role).lower() == "admin":
        return copy.deepcopy(data)

    return {
        "products": [
            {
                "id": item["id"],
                "name": item["name"],
                "sku": item["sku"],
                "category": item["category"],
                "packing": item["packing"],
                "stock": item["stock"],
                "min": item["min"],
                "status": item["status"],
            }
            for item in data.get("products", [])
        ],
        "materials": [
            {
                "id": item["id"],
                "name": item["name"],
                "sku": item["sku"],
                "unit": item["unit"],
                "stock": item["stock"],
                "reorder": item["reorder"],
            }
            for item in data.get("materials", [])
        ],
        "orders": [],
        "expenses": [],
    }
