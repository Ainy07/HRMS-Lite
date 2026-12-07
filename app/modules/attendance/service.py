from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status

from app.common.pagination import PaginationParams, build_meta
from app.core.permissions import Role, resolve_user_employee_id


def _today_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _serialize_attendance(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "employee_id": doc["employee_id"],
        "date": doc["date"],
        "check_in": doc.get("check_in"),
        "check_out": doc.get("check_out"),
        "status": doc.get("status", "PRESENT"),
        "source": doc.get("source", "SELF_SERVICE"),
        "late_minutes": doc.get("late_minutes", 0),
        "duration_minutes": doc.get("duration_minutes", 0),
        "correction_status": doc.get("correction_status"),
        "notes": doc.get("notes", ""),
    }


def _serialize_correction(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "employee_id": doc["employee_id"],
        "date": doc["date"],
        "requested_status": doc["requested_status"],
        "reason": doc["reason"],
        "status": doc.get("status", "PENDING"),
        "reviewed_by": doc.get("reviewed_by"),
        "review_note": doc.get("review_note", ""),
        "created_at": doc.get("created_at"),
    }


def _resolve_target_employee_id(current_user: dict, requested_emp_id: str | None) -> str:
    if current_user["role"] in (Role.ADMIN.value, Role.HR.value) and requested_emp_id:
        return requested_emp_id
    return resolve_user_employee_id(current_user)


def _calculate_late_minutes(now: datetime) -> int:
    # Default 09:30 UTC shift start with 15 min grace
    shift_start = now.replace(hour=9, minute=30, second=0, microsecond=0)
    diff = int((now - shift_start).total_seconds() // 60)
    return max(0, diff - 15) if diff > 15 else 0


async def check_in(db, current_user: dict, requested_emp_id: str | None, notes: str = "") -> dict:
    emp_id = _resolve_target_employee_id(current_user, requested_emp_id)
    today = _today_str()

    # Idempotency: return existing record if already checked in today
    existing = await db["attendance"].find_one({"employee_id": emp_id, "date": today})
    if existing:
        return _serialize_attendance(existing)

    now = datetime.now(timezone.utc)
    late_mins = _calculate_late_minutes(now)
    att_status = "LATE" if late_mins > 0 else "PRESENT"

    doc = {
        "employee_id": emp_id,
        "date": today,
        "check_in": now.isoformat(),
        "check_out": None,
        "status": att_status,
        "source": "SELF_SERVICE",
        "late_minutes": late_mins,
        "duration_minutes": 0,
        "correction_status": None,
        "notes": notes,
        "created_at": now,
        "updated_at": now,
        "created_by": current_user["id"],
    }
    res = await db["attendance"].insert_one(doc)
    created = await db["attendance"].find_one({"_id": res.inserted_id})
    return _serialize_attendance(created)


async def check_out(db, current_user: dict, requested_emp_id: str | None) -> dict:
    emp_id = _resolve_target_employee_id(current_user, requested_emp_id)
    today = _today_str()

    existing = await db["attendance"].find_one({"employee_id": emp_id, "date": today})
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot check out before checking in today",
        )

    # Idempotency: if already checked out, return existing record
    if existing.get("check_out"):
        return _serialize_attendance(existing)

    now = datetime.now(timezone.utc)
    duration_mins = 0
    if existing.get("check_in"):
        try:
            cin = datetime.fromisoformat(existing["check_in"])
            duration_mins = max(0, int((now - cin).total_seconds() // 60))
        except ValueError:
            duration_mins = 0

    await db["attendance"].update_one(
        {"_id": existing["_id"]},
        {
            "$set": {
                "check_out": now.isoformat(),
                "duration_minutes": duration_mins,
                "updated_at": now,
                "updated_by": current_user["id"],
            }
        },
    )
    updated = await db["attendance"].find_one({"_id": existing["_id"]})
    return _serialize_attendance(updated)


async def mark_attendance_admin(db, payload, actor_id: str) -> dict:
    now = datetime.now(timezone.utc)
    existing = await db["attendance"].find_one(
        {"employee_id": payload.employee_id, "date": payload.date}
    )
    if existing:
        await db["attendance"].update_one(
            {"_id": existing["_id"]},
            {
                "$set": {
                    "status": payload.status,
                    "notes": payload.notes,
                    "source": "MANUAL_HR",
                    "updated_at": now,
                    "updated_by": actor_id,
                }
            },
        )
        updated = await db["attendance"].find_one({"_id": existing["_id"]})
        return _serialize_attendance(updated)

    doc = {
        "employee_id": payload.employee_id,
        "date": payload.date,
        "check_in": None,
        "check_out": None,
        "status": payload.status,
        "source": "MANUAL_HR",
        "late_minutes": 0,
        "duration_minutes": 0,
        "correction_status": None,
        "notes": payload.notes,
        "created_at": now,
        "updated_at": now,
        "created_by": actor_id,
    }
    res = await db["attendance"].insert_one(doc)
    created = await db["attendance"].find_one({"_id": res.inserted_id})
    return _serialize_attendance(created)


async def list_attendance(
    db,
    current_user: dict,
    pagination: PaginationParams,
    employee_id: str | None = None,
    att_status: str | None = None,
    date_val: str | None = None,
) -> tuple[list[dict], dict]:
    query: dict = {}
    if current_user["role"] == Role.EMPLOYEE.value:
        query["employee_id"] = resolve_user_employee_id(current_user)
    elif employee_id:
        query["employee_id"] = employee_id

    if att_status:
        query["status"] = att_status
    if date_val:
        query["date"] = date_val

    total = await db["attendance"].count_documents(query)
    cursor = (
        db["attendance"]
        .find(query)
        .sort("date", -1)
        .skip(pagination.skip)
        .limit(pagination.limit)
    )
    items = [_serialize_attendance(doc) async for doc in cursor]
    return items, build_meta(pagination.page, pagination.limit, total)


async def get_attendance_summary(db, current_user: dict, employee_id: str | None = None) -> dict:
    query: dict = {}
    if current_user["role"] == Role.EMPLOYEE.value:
        query["employee_id"] = resolve_user_employee_id(current_user)
    elif employee_id:
        query["employee_id"] = employee_id

    counts = {"PRESENT": 0, "LATE": 0, "ABSENT": 0, "HALF_DAY": 0, "ON_LEAVE": 0, "total": 0}
    async for doc in db["attendance"].find(query):
        st = doc.get("status", "PRESENT")
        if st in counts:
            counts[st] += 1
        counts["total"] += 1
    return counts


async def create_correction_request(db, current_user: dict, payload) -> dict:
    emp_id = resolve_user_employee_id(current_user)
    now = datetime.now(timezone.utc)
    doc = {
        "employee_id": emp_id,
        "date": payload.date,
        "requested_status": payload.requested_status,
        "reason": payload.reason.strip(),
        "status": "PENDING",
        "reviewed_by": None,
        "review_note": "",
        "created_at": now,
        "updated_at": now,
    }
    res = await db["attendance_corrections"].insert_one(doc)
    created = await db["attendance_corrections"].find_one({"_id": res.inserted_id})
    return _serialize_correction(created)


async def list_corrections(db, current_user: dict) -> list[dict]:
    query: dict = {}
    if current_user["role"] == Role.EMPLOYEE.value:
        query["employee_id"] = resolve_user_employee_id(current_user)
    cursor = db["attendance_corrections"].find(query).sort("created_at", -1).limit(50)
    return [_serialize_correction(doc) async for doc in cursor]


async def review_correction(db, correction_id: str, payload, reviewer_id: str) -> dict:
    query = (
        {"_id": ObjectId(correction_id)}
        if ObjectId.is_valid(correction_id)
        else {"_id": correction_id}
    )
    corr = await db["attendance_corrections"].find_one(query)
    if not corr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Correction request not found")
    if corr.get("status") != "PENDING":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Correction already reviewed")

    now = datetime.now(timezone.utc)
    await db["attendance_corrections"].update_one(
        query,
        {
            "$set": {
                "status": payload.status,
                "reviewed_by": reviewer_id,
                "review_note": payload.review_note,
                "updated_at": now,
            }
        },
    )

    if payload.status == "APPROVED":
        att_query = {"employee_id": corr["employee_id"], "date": corr["date"]}
        existing_att = await db["attendance"].find_one(att_query)
        if existing_att:
            await db["attendance"].update_one(
                att_query,
                {
                    "$set": {
                        "status": corr["requested_status"],
                        "correction_status": "APPROVED",
                        "updated_at": now,
                        "updated_by": reviewer_id,
                    }
                },
            )
        else:
            await db["attendance"].insert_one(
                {
                    "employee_id": corr["employee_id"],
                    "date": corr["date"],
                    "check_in": None,
                    "check_out": None,
                    "status": corr["requested_status"],
                    "source": "CORRECTION",
                    "late_minutes": 0,
                    "duration_minutes": 0,
                    "correction_status": "APPROVED",
                    "notes": corr["reason"],
                    "created_at": now,
                    "updated_at": now,
                }
            )

    updated = await db["attendance_corrections"].find_one(query)
    return _serialize_correction(updated)
