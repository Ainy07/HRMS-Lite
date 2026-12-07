from datetime import datetime, timezone
from fastapi import APIRouter, Depends

from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, get_current_user, resolve_user_employee_id
from app.modules.leaves.service import ensure_leave_balances

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview")
async def dashboard_overview(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    role = current_user["role"]

    if role == Role.EMPLOYEE.value:
        emp_id = resolve_user_employee_id(current_user)
        total_att = await db["attendance"].count_documents({"employee_id": emp_id})
        present_att = await db["attendance"].count_documents(
            {"employee_id": emp_id, "status": {"$in": ["PRESENT", "LATE"]}}
        )
        pending_leaves = await db["leaves"].count_documents(
            {"employee_id": emp_id, "status": "PENDING"}
        )
        today_record = await db["attendance"].find_one({"employee_id": emp_id, "date": today})
        balances = await ensure_leave_balances(db, emp_id) if emp_id != "__none__" else []

        recent_attendance = []
        async for doc in db["attendance"].find({"employee_id": emp_id}).sort("date", -1).limit(5):
            recent_attendance.append(
                {
                    "id": str(doc["_id"]),
                    "date": doc["date"],
                    "check_in": doc.get("check_in"),
                    "check_out": doc.get("check_out"),
                    "status": doc.get("status", "PRESENT"),
                }
            )

        upcoming_holidays = []
        async for h in db["holidays"].find({}).sort("date", 1).limit(5):
            upcoming_holidays.append({"id": str(h["_id"]), "name": h["name"], "date": h["date"]})

        return success_response(
            data={
                "role": role,
                "attendance_rate": round((present_att / total_att) * 100, 1) if total_att else 0,
                "total_records": total_att,
                "pending_leaves": pending_leaves,
                "today_checked_in": bool(today_record and today_record.get("check_in")),
                "today_checked_out": bool(today_record and today_record.get("check_out")),
                "leave_balances": balances,
                "recent_attendance": recent_attendance,
                "upcoming_holidays": upcoming_holidays,
            },
            message="Employee overview fetched",
        )

    total_employees = await db["employees"].count_documents({})
    active_employees = await db["employees"].count_documents({"status": {"$ne": "INACTIVE"}})
    departments_count = await db["departments"].count_documents({"is_active": True})
    pending_corrections = await db["attendance_corrections"].count_documents({"status": "PENDING"})

    today_present = await db["attendance"].count_documents(
        {"date": today, "status": {"$in": ["PRESENT", "Present", "LATE", "Late"]}}
    )
    today_absent = await db["attendance"].count_documents(
        {"date": today, "status": {"$in": ["ABSENT", "Absent"]}}
    )
    today_on_leave = await db["attendance"].count_documents(
        {"date": today, "status": {"$in": ["ON_LEAVE", "Leave"]}}
    )

    overall_present = await db["attendance"].count_documents(
        {"status": {"$in": ["PRESENT", "Present", "LATE", "Late"]}}
    )
    overall_absent = await db["attendance"].count_documents(
        {"status": {"$in": ["ABSENT", "Absent"]}}
    )
    overall_on_leave = await db["attendance"].count_documents(
        {"status": {"$in": ["ON_LEAVE", "Leave"]}}
    )

    dept_counts: dict[str, int] = {}
    async for emp in db["employees"].find({"status": {"$ne": "INACTIVE"}}):
        dept = emp.get("department") or "General"
        dept_counts[dept] = dept_counts.get(dept, 0) + 1

    dept_dist = [{"name": name, "value": count} for name, count in dept_counts.items()]

    if role == Role.HR.value:
        pending_emp_leaves = await db["leaves"].count_documents(
            {"status": "PENDING", "applicant_role": "EMPLOYEE"}
        )
        exceptions = []
        async for doc in (
            db["attendance"]
            .find({"date": today, "status": {"$in": ["LATE", "ABSENT"]}})
            .limit(10)
        ):
            exceptions.append(
                {
                    "id": str(doc["_id"]),
                    "employee_id": doc["employee_id"],
                    "status": doc["status"],
                    "late_minutes": doc.get("late_minutes", 0),
                }
            )
        return success_response(
            data={
                "role": role,
                "total_employees": total_employees,
                "active_employees": active_employees,
                "departments_count": departments_count,
                "pending_leaves": pending_emp_leaves,
                "pending_corrections": pending_corrections,
                "today_attendance": {
                    "present": today_present,
                    "absent": today_absent,
                    "on_leave": today_on_leave,
                },
                "department_distribution": dept_dist,
                "attendance_exceptions": exceptions,
            },
            message="HR overview fetched",
        )

    # ADMIN overview (full control)
    total_hr_users = await db["users"].count_documents({"role": Role.HR.value, "is_active": True})
    pending_leaves = await db["leaves"].count_documents({"status": "PENDING"})
    recent_audits = []
    async for doc in db["audit_logs"].find({}).sort("created_at", -1).limit(5):
        recent_audits.append(
            {
                "id": str(doc["_id"]),
                "actor_email": doc.get("actor_email", ""),
                "action": doc["action"],
                "resource": doc["resource"],
                "details": doc.get("details", ""),
                "created_at": doc.get("created_at"),
            }
        )

    return success_response(
        data={
            "role": role,
            "total_employees": total_employees,
            "active_employees": active_employees,
            "total_hr_users": total_hr_users,
            "departments_count": departments_count,
            "pending_leaves": pending_leaves,
            "pending_corrections": pending_corrections,
            "today_attendance": {
                "present": today_present,
                "absent": today_absent,
                "on_leave": today_on_leave,
            },
            "overall_attendance": {
                "present": overall_present,
                "absent": overall_absent,
                "on_leave": overall_on_leave,
            },
            "department_distribution": dept_dist,
            "recent_audits": recent_audits,
        },
        message="Admin overview fetched",
    )
