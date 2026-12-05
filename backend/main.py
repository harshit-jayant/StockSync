"""FastAPI application entrypoint for StockSync."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from auth_service import migrate_auth_schema
from backend.routers import admin, auth, inventory


@asynccontextmanager
async def lifespan(_app: FastAPI):
    migrate_auth_schema()
    yield


app = FastAPI(
    title="StockSync API",
    version="1.0.0",
    lifespan=lifespan,
)

cors_origins_env = os.environ.get(
    "STOCKSYNC_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
)
cors_origins = [origin.strip() for origin in cors_origins_env.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(inventory.router)
app.include_router(admin.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
