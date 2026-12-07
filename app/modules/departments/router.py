from fastapi import APIRouter, Depends, Query, status

from app.common.pagination import PaginationParams
from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, require_roles
from app.modules.audit_logs.service import log_audit
from app.modules.departments.schemas import DepartmentCreate, DepartmentUpdate
from app.modules.departments.service import (
    create_department,
    delete_department,
    list_departments,
    update_department,
)

router = APIRouter(prefix="/departments", tags=["Departments"])
AdminOrHR = require_roles(Role.ADMIN, Role.HR)


@router.get("")
async def get_departments(
    pagination: PaginationParams = Depends(),
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    items, meta = await list_departments(db, pagination, search=search, is_active=is_active)
    return success_response(data=items, message="Departments fetched successfully", meta=meta)


@router.post("", status_code=status.HTTP_201_CREATED)
async def add_department(
    payload: DepartmentCreate,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    dept = await create_department(db, payload, actor_id=current_user["id"])
    return success_response(data=dept, message="Department created successfully")


@router.patch("/{dept_id}")
async def edit_department(
    dept_id: str,
    payload: DepartmentUpdate,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    dept = await update_department(db, dept_id, payload, actor_id=current_user["id"])
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="UPDATE_DEPARTMENT",
        resource="departments",
        resource_id=dept["id"],
        details=f"Updated department {dept['code']} ({dept['name']})",
    )
    return success_response(data=dept, message="Department updated successfully")


@router.delete("/{dept_id}")
async def remove_department(
    dept_id: str,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    dept = await delete_department(db, dept_id)
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="DELETE_DEPARTMENT",
        resource="departments",
        resource_id=dept["id"],
        details=f"Deleted department {dept['code']} ({dept['name']})",
    )
    return success_response(data=None, message="Department deleted successfully")
