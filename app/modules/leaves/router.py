from fastapi import APIRouter, Depends, Query, status

from app.common.pagination import PaginationParams
from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, get_current_user, require_roles
from app.modules.audit_logs.service import log_audit
from app.modules.notifications.service import create_notification
from app.modules.leaves.schemas import LeaveApplyRequest, LeaveDecisionRequest
from app.modules.leaves.service import (
    apply_leave,
    approve_leave,
    cancel_leave,
    get_leave_balances,
    list_leaves,
    reject_leave,
)

router = APIRouter(prefix="/leaves", tags=["Leaves"])
AdminOrHR = require_roles(Role.ADMIN, Role.HR)


@router.get("/balances")
async def leave_balances(
    employee_id: str | None = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    balances = await get_leave_balances(db, current_user, employee_id=employee_id)
    return success_response(data=balances, message="Leave balances fetched")


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_leave(
    payload: LeaveApplyRequest,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    leave = await apply_leave(db, current_user, payload)
    return success_response(data=leave, message="Leave request submitted")


@router.get("")
async def get_leaves(
    pagination: PaginationParams = Depends(),
    leave_status: str | None = Query(default=None, alias="status"),
    employee_id: str | None = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    items, meta = await list_leaves(
        db, current_user, pagination, leave_status=leave_status, employee_id=employee_id
    )
    return success_response(data=items, message="Leave requests fetched", meta=meta)


@router.patch("/{leave_id}/approve")
async def approve(
    leave_id: str,
    payload: LeaveDecisionRequest | None = None,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    note = payload.review_note if payload else ""
    leave = await approve_leave(db, leave_id, reviewer=current_user, review_note=note)
    await create_notification(
        db,
        recipient_id=leave["employee_id"],
        title="Leave Approved",
        message=f"Your {leave['leave_type']} leave ({leave['start_date']} to {leave['end_date']}) was approved.",
        notif_type="LEAVE_APPROVED",
    )
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="APPROVE_LEAVE",
        resource="leaves",
        resource_id=leave["id"],
        details=f"Approved {leave['total_days']}d {leave['leave_type']} for {leave['employee_id']}",
    )
    return success_response(data=leave, message="Leave request approved")


@router.patch("/{leave_id}/reject")
async def reject(
    leave_id: str,
    payload: LeaveDecisionRequest | None = None,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    note = payload.review_note if payload else ""
    leave = await reject_leave(db, leave_id, reviewer=current_user, review_note=note)
    await create_notification(
        db,
        recipient_id=leave["employee_id"],
        title="Leave Rejected",
        message=f"Your {leave['leave_type']} leave ({leave['start_date']} to {leave['end_date']}) was rejected.",
        notif_type="LEAVE_REJECTED",
    )
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="REJECT_LEAVE",
        resource="leaves",
        resource_id=leave["id"],
        details=f"Rejected leave for {leave['employee_id']}",
    )
    return success_response(data=leave, message="Leave request rejected")


@router.patch("/{leave_id}/cancel")
async def cancel(
    leave_id: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    leave = await cancel_leave(db, leave_id, current_user)
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="CANCEL_LEAVE",
        resource="leaves",
        resource_id=leave["id"],
        details=f"Cancelled leave request for {leave['employee_id']}",
    )
    return success_response(data=leave, message="Leave request cancelled")
