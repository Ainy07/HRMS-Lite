from fastapi import APIRouter, Depends, status

from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, get_current_user, require_roles
from app.modules.shifts.schemas import ShiftAssignRequest, ShiftCreate
from app.modules.shifts.service import assign_shift, create_shift, list_shifts

router = APIRouter(prefix="/shifts", tags=["Shifts"])
AdminOrHR = require_roles(Role.ADMIN, Role.HR)


@router.get("")
async def get_shifts(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    items = await list_shifts(db)
    return success_response(data=items, message="Shifts fetched successfully")


@router.post("", status_code=status.HTTP_201_CREATED)
async def add_shift(
    payload: ShiftCreate,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    shift = await create_shift(db, payload, actor_id=current_user["id"])
    return success_response(data=shift, message="Shift created successfully")


@router.post("/assign", status_code=status.HTTP_201_CREATED)
async def assign_employee_shift(
    payload: ShiftAssignRequest,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    assignment = await assign_shift(db, payload, actor_id=current_user["id"])
    return success_response(data=assignment, message="Shift assigned to employee")
