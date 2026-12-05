"""Administrator routes for employee management and audit logs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from auth_service import (
    AuthDatabaseError,
    AuthenticationError,
    AuthorizationError,
    create_employee,
    list_audit_logs,
    list_users,
    reset_employee_password,
    set_employee_active,
)
from backend.security import require_admin_user

router = APIRouter(prefix="/api/admin", tags=["admin"])


class CreateEmployeeRequest(BaseModel):
    full_name: str
    email: str


class SetActiveRequest(BaseModel):
    is_active: bool


@router.get("/employees")
def get_employees(user: dict = Depends(require_admin_user)):
    try:
        users = list_users(user["id"])
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    return {"users": users}


@router.post("/employees", status_code=status.HTTP_201_CREATED)
def add_employee(
    payload: CreateEmployeeRequest,
    user: dict = Depends(require_admin_user),
):
    try:
        employee, temporary_password = create_employee(
            user["id"], payload.full_name, payload.email
        )
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    return {"user": employee, "temporary_password": temporary_password}


@router.patch("/employees/{employee_id}/active")
def toggle_employee_active(
    employee_id: int,
    payload: SetActiveRequest,
    user: dict = Depends(require_admin_user),
):
    try:
        updated = set_employee_active(user["id"], employee_id, payload.is_active)
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    return {"user": updated}


@router.post("/employees/{employee_id}/reset-password")
def reset_password(
    employee_id: int,
    user: dict = Depends(require_admin_user),
):
    try:
        updated, temporary_password = reset_employee_password(user["id"], employee_id)
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except AuthenticationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    return {"user": updated, "temporary_password": temporary_password}


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = Query(default=250, ge=1, le=500),
    user: dict = Depends(require_admin_user),
):
    try:
        items = list_audit_logs(user["id"], limit=limit)
    except AuthorizationError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except AuthDatabaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    return {"items": items}
