import csv
import io
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, get_current_user, require_roles

router = APIRouter(prefix="/reports", tags=["Reports"])
AdminOrHR = require_roles(Role.ADMIN, Role.HR)


def _csv_response(rows: list[dict], fieldnames: list[str], filename: str) -> StreamingResponse:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: row.get(k, "") for k in fieldnames})
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/attendance")
async def attendance_report(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    employee_id: str | None = Query(default=None),
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    query: dict = {}
    if current_user["role"] == Role.EMPLOYEE.value:
        query["employee_id"] = current_user.get("employee_id") or "__none__"
    elif employee_id:
        query["employee_id"] = employee_id

    rows = []
    async for doc in db["attendance"].find(query).sort("date", -1).limit(500):
        rows.append(
            {
                "employee_id": doc.get("employee_id", ""),
                "date": doc.get("date", ""),
                "status": doc.get("status", ""),
                "late_minutes": doc.get("late_minutes", 0),
                "duration_minutes": doc.get("duration_minutes", 0),
                "source": doc.get("source", ""),
            }
        )

    if format == "csv":
        return _csv_response(
            rows,
            ["employee_id", "date", "status", "late_minutes", "duration_minutes", "source"],
            "attendance-report.csv",
        )
    return success_response(data=rows, message="Attendance report generated")


@router.get("/leaves")
async def leaves_report(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    query: dict = {}
    if current_user["role"] == Role.EMPLOYEE.value:
        query["employee_id"] = current_user.get("employee_id") or "__none__"

    rows = []
    async for doc in db["leaves"].find(query).sort("created_at", -1).limit(500):
        rows.append(
            {
                "employee_id": doc.get("employee_id", ""),
                "employee_name": doc.get("employee_name", ""),
                "leave_type": doc.get("leave_type", ""),
                "start_date": doc.get("start_date", ""),
                "end_date": doc.get("end_date", ""),
                "total_days": doc.get("total_days", 0),
                "status": doc.get("status", ""),
            }
        )

    if format == "csv":
        return _csv_response(
            rows,
            ["employee_id", "employee_name", "leave_type", "start_date", "end_date", "total_days", "status"],
            "leaves-report.csv",
        )
    return success_response(data=rows, message="Leave utilization report generated")


@router.get("/departments")
async def departments_report(
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    counts: dict[str, int] = {}
    async for emp in db["employees"].find({"status": {"$ne": "INACTIVE"}}):
        dept = emp.get("department") or "General"
        counts[dept] = counts.get(dept, 0) + 1
    data = [{"department": k, "active_employees": v} for k, v in counts.items()]
    return success_response(data=data, message="Department report generated")
