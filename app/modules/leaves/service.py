from datetime import date, datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status

from app.common.pagination import PaginationParams, build_meta
from app.core.permissions import Role, resolve_user_employee_id

DEFAULT_QUOTAS = {
    "CASUAL": 12,
    "SICK": 8,
    "EARNED": 15,
}


def _serialize_leave(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "employee_id": doc["employee_id"],
        "employee_name": doc.get("employee_name", ""),
        "applicant_user_id": doc.get("applicant_user_id"),
        "applicant_role": doc.get("applicant_role", "EMPLOYEE"),
        "leave_type": doc["leave_type"],
        "start_date": doc["start_date"],
        "end_date": doc["end_date"],
        "total_days": doc["total_days"],
        "reason": doc["reason"],
        "status": doc["status"],
        "approved_by": doc.get("approved_by"),
        "review_note": doc.get("review_note", ""),
        "reviewed_at": doc.get("reviewed_at"),
        "created_at": doc.get("created_at"),
    }


def _serialize_balance(doc: dict) -> dict:
    return {
        "employee_id": doc["employee_id"],
        "leave_type": doc["leave_type"],
        "allocated": doc["allocated"],
        "used": doc["used"],
        "available": doc["available"],
    }


async def ensure_leave_balances(db, employee_id: str) -> list[dict]:
    now = datetime.now(timezone.utc)
    balances = []
    for leave_type, quota in DEFAULT_QUOTAS.items():
        existing = await db["leave_balances"].find_one(
            {"employee_id": employee_id, "leave_type": leave_type}
        )
        if not existing:
            doc = {
                "employee_id": employee_id,
                "leave_type": leave_type,
                "allocated": quota,
                "used": 0,
                "available": quota,
                "created_at": now,
                "updated_at": now,
            }
            await db["leave_balances"].insert_one(doc)
            existing = doc
        balances.append(_serialize_balance(existing))
    return balances


async def get_leave_balances(db, current_user: dict, employee_id: str | None = None) -> list[dict]:
    if current_user["role"] in (Role.ADMIN.value, Role.HR.value) and employee_id:
        target_emp = employee_id
    else:
        target_emp = resolve_user_employee_id(current_user)
    return await ensure_leave_balances(db, target_emp)


async def apply_leave(db, current_user: dict, payload) -> dict:
    emp_id = resolve_user_employee_id(current_user)

    try:
        start = date.fromisoformat(payload.start_date)
        end = date.fromisoformat(payload.end_date)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid date format")

    if end < start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end_date cannot be earlier than start_date",
        )

    total_days = (end - start).days + 1

    # Check overlapping PENDING or APPROVED leave requests
    existing_cursor = db["leaves"].find(
        {"employee_id": emp_id, "status": {"$in": ["PENDING", "APPROVED"]}}
    )
    async for existing in existing_cursor:
        if existing["start_date"] <= payload.end_date and existing["end_date"] >= payload.start_date:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Overlapping leave request already exists for these dates",
            )

    # Validate available balance (do not deduct until approved!)
    balances = await ensure_leave_balances(db, emp_id)
    bal = next((b for b in balances if b["leave_type"] == payload.leave_type), None)
    if not bal or bal["available"] < total_days:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient {payload.leave_type} leave balance",
        )

    now = datetime.now(timezone.utc)
    doc = {
        "employee_id": emp_id,
        "employee_name": current_user.get("name", emp_id),
        "applicant_user_id": current_user["id"],
        "applicant_role": current_user["role"],
        "leave_type": payload.leave_type,
        "start_date": payload.start_date,
        "end_date": payload.end_date,
        "total_days": total_days,
        "reason": payload.reason.strip(),
        "status": "PENDING",
        "approved_by": None,
        "review_note": "",
        "reviewed_at": None,
        "created_at": now,
        "updated_at": now,
    }
    res = await db["leaves"].insert_one(doc)
    created = await db["leaves"].find_one({"_id": res.inserted_id})
    return _serialize_leave(created)


async def list_leaves(
    db,
    current_user: dict,
    pagination: PaginationParams,
    leave_status: str | None = None,
    employee_id: str | None = None,
) -> tuple[list[dict], dict]:
    query: dict = {}
    if current_user["role"] == Role.EMPLOYEE.value:
        query["employee_id"] = resolve_user_employee_id(current_user)
    elif employee_id:
        query["employee_id"] = employee_id

    if leave_status:
        query["status"] = leave_status

    total = await db["leaves"].count_documents(query)
    cursor = (
        db["leaves"]
        .find(query)
        .sort("created_at", -1)
        .skip(pagination.skip)
        .limit(pagination.limit)
    )
    items = [_serialize_leave(doc) async for doc in cursor]
    return items, build_meta(pagination.page, pagination.limit, total)


def _validate_leave_reviewer(leave: dict, reviewer: dict) -> None:
    """Enforce strict non-self-approval and role hierarchy for leave decisions."""
    reviewer_id = reviewer["id"]
    reviewer_role = reviewer["role"]
    reviewer_emp_id = reviewer.get("employee_id")

    if leave.get("applicant_user_id") == reviewer_id or (
        reviewer_emp_id and leave.get("employee_id") == reviewer_emp_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot approve or reject your own leave request",
        )

    applicant_role = leave.get("applicant_role", Role.EMPLOYEE.value)
    if applicant_role == Role.ADMIN.value and reviewer_role != Role.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin leave requests must be reviewed by another Admin",
        )
    if applicant_role == Role.HR.value and reviewer_role != Role.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="HR leave requests must be reviewed by an Admin",
        )
    if reviewer_role not in (Role.ADMIN.value, Role.HR.value):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only authorized HR or Admin reviewers can decide leave requests",
        )


async def approve_leave(db, leave_id: str, reviewer: dict, review_note: str = "") -> dict:
    query = {"_id": ObjectId(leave_id)} if ObjectId.is_valid(leave_id) else {"_id": leave_id}
    leave = await db["leaves"].find_one(query)
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    _validate_leave_reviewer(leave, reviewer)
    if leave["status"] != "PENDING":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Leave request already reviewed")

    await ensure_leave_balances(db, leave["employee_id"])
    total_days = leave["total_days"]

    # Conditional atomic deduction so concurrent approvals cannot overspend balance
    bal_res = await db["leave_balances"].update_one(
        {
            "employee_id": leave["employee_id"],
            "leave_type": leave["leave_type"],
            "available": {"$gte": total_days},
        },
        {
            "$inc": {"used": total_days, "available": -total_days},
            "$set": {"updated_at": datetime.now(timezone.utc)},
        },
    )
    if bal_res is not None and getattr(bal_res, "modified_count", 1) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient leave balance at approval time",
        )

    now = datetime.now(timezone.utc)
    await db["leaves"].update_one(
        query,
        {
            "$set": {
                "status": "APPROVED",
                "approved_by": reviewer["id"],
                "review_note": review_note,
                "reviewed_at": now,
                "updated_at": now,
            }
        },
    )
    updated = await db["leaves"].find_one(query)
    return _serialize_leave(updated)


async def reject_leave(db, leave_id: str, reviewer: dict, review_note: str = "") -> dict:
    query = {"_id": ObjectId(leave_id)} if ObjectId.is_valid(leave_id) else {"_id": leave_id}
    leave = await db["leaves"].find_one(query)
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")
    _validate_leave_reviewer(leave, reviewer)
    if leave["status"] != "PENDING":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Leave request already reviewed")

    now = datetime.now(timezone.utc)
    await db["leaves"].update_one(
        query,
        {
            "$set": {
                "status": "REJECTED",
                "approved_by": reviewer["id"],
                "review_note": review_note,
                "reviewed_at": now,
                "updated_at": now,
            }
        },
    )
    updated = await db["leaves"].find_one(query)
    return _serialize_leave(updated)


async def cancel_leave(db, leave_id: str, current_user: dict) -> dict:
    query = {"_id": ObjectId(leave_id)} if ObjectId.is_valid(leave_id) else {"_id": leave_id}
    leave = await db["leaves"].find_one(query)
    if not leave:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Leave request not found")

    is_owner = leave.get("applicant_user_id") == current_user["id"] or (
        current_user.get("employee_id") and leave.get("employee_id") == current_user.get("employee_id")
    )
    if not is_owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only cancel your own leave request",
        )
    if leave["status"] != "PENDING":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending leave requests can be cancelled",
        )

    now = datetime.now(timezone.utc)
    await db["leaves"].update_one(
        query,
        {"$set": {"status": "CANCELLED", "updated_at": now}},
    )
    updated = await db["leaves"].find_one(query)
    return _serialize_leave(updated)
