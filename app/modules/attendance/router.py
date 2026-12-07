from fastapi import APIRouter, Depends, Query, status

from app.common.pagination import PaginationParams
from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, get_current_user, require_roles
from app.modules.attendance.schemas import (
    CheckInRequest,
    CheckOutRequest,
    CorrectionDecision,
    CorrectionRequestCreate,
    MarkAttendanceRequest,
)
from app.modules.attendance.service import (
    check_in,
    check_out,
    create_correction_request,
    get_attendance_summary,
    list_attendance,
    list_corrections,
    mark_attendance_admin,
    review_correction,
)

router = APIRouter(prefix="/attendance", tags=["Attendance"])
AdminOrHR = require_roles(Role.ADMIN, Role.HR)


@router.post("/check-in")
async def self_check_in(
    payload: CheckInRequest | None = None,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    req_emp = payload.employee_id if payload else None
    notes = payload.notes if payload else ""
    record = await check_in(db, current_user, req_emp, notes)
    return success_response(data=record, message="Check-in recorded")


@router.post("/check-out")
async def self_check_out(
    payload: CheckOutRequest | None = None,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    req_emp = payload.employee_id if payload else None
    record = await check_out(db, current_user, req_emp)
    return success_response(data=record, message="Check-out recorded")


@router.post("/mark")
async def mark_attendance(
    payload: MarkAttendanceRequest,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    record = await mark_attendance_admin(db, payload, actor_id=current_user["id"])
    return success_response(data=record, message="Attendance marked")


@router.get("")
async def get_attendance(
    pagination: PaginationParams = Depends(),
    employee_id: str | None = Query(default=None),
    att_status: str | None = Query(default=None, alias="status"),
    date_val: str | None = Query(default=None, alias="date"),
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    items, meta = await list_attendance(
        db, current_user, pagination, employee_id=employee_id, att_status=att_status, date_val=date_val
    )
    return success_response(data=items, message="Attendance fetched successfully", meta=meta)


@router.get("/summary")
async def attendance_summary(
    employee_id: str | None = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    summary = await get_attendance_summary(db, current_user, employee_id=employee_id)
    return success_response(data=summary, message="Attendance summary fetched")


@router.post("/corrections", status_code=status.HTTP_201_CREATED)
async def submit_correction(
    payload: CorrectionRequestCreate,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    corr = await create_correction_request(db, current_user, payload)
    return success_response(data=corr, message="Correction request submitted")


@router.get("/corrections")
async def get_corrections(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    items = await list_corrections(db, current_user)
    return success_response(data=items, message="Correction requests fetched")


@router.patch("/corrections/{correction_id}")
async def decide_correction(
    correction_id: str,
    payload: CorrectionDecision,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    corr = await review_correction(db, correction_id, payload, reviewer_id=current_user["id"])
    return success_response(data=corr, message="Correction request reviewed")
