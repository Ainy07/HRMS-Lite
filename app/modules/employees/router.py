from fastapi import APIRouter, Depends, Query, status

from app.common.pagination import PaginationParams
from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, enforce_employee_ownership, get_current_user, require_roles
from app.modules.audit_logs.service import log_audit
from app.modules.employees.schemas import EmployeeCreate, EmployeeStatusUpdate, EmployeeUpdate
from app.modules.employees.service import (
    _serialize_employee,
    create_employee,
    get_employee_doc,
    list_employees,
    update_employee,
    update_employee_status,
)

router = APIRouter(prefix="/employees", tags=["Employees"])
AdminOrHR = require_roles(Role.ADMIN, Role.HR)


@router.get("")
async def get_employees(
    pagination: PaginationParams = Depends(),
    department: str | None = Query(default=None),
    emp_status: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    items, meta = await list_employees(
        db,
        pagination,
        department=department,
        emp_status=emp_status,
        search=search,
    )
    return success_response(data=items, message="Employees fetched successfully", meta=meta)


@router.post("", status_code=status.HTTP_201_CREATED)
async def add_employee(
    payload: EmployeeCreate,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    emp = await create_employee(db, payload, actor_id=current_user["id"])
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="CREATE_EMPLOYEE",
        resource="employees",
        resource_id=emp["id"],
        details=f"Onboarded {emp['employee_code']} ({emp['full_name']})",
    )
    return success_response(data=emp, message="Employee created successfully")


@router.get("/{emp_id}")
async def get_employee_by_id(
    emp_id: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    doc = await get_employee_doc(db, emp_id)
    enforce_employee_ownership(current_user, doc)
    return success_response(data=_serialize_employee(doc), message="Employee fetched successfully")


@router.patch("/{emp_id}")
async def edit_employee(
    emp_id: str,
    payload: EmployeeUpdate,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    emp = await update_employee(db, emp_id, payload, actor_id=current_user["id"])
    return success_response(data=emp, message="Employee updated successfully")


@router.patch("/{emp_id}/status")
async def change_employee_status(
    emp_id: str,
    payload: EmployeeStatusUpdate,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    emp = await update_employee_status(db, emp_id, payload.status, actor_id=current_user["id"])
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="UPDATE_EMPLOYEE_STATUS",
        resource="employees",
        resource_id=emp["id"],
        details=f"Set status={emp['status']} for {emp['employee_code']}",
    )
    return success_response(data=emp, message="Employee status updated successfully")
