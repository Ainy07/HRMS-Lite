from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status

from app.common.pagination import PaginationParams, build_meta
from app.core.security import hash_password


def _serialize_employee(doc: dict) -> dict:
    full_name = doc.get("full_name") or f"{doc.get('first_name', '')} {doc.get('last_name', '')}".strip()
    emp_code = doc.get("employee_code") or doc.get("employee_id", "")
    return {
        "id": str(doc["_id"]),
        "employee_code": emp_code,
        "employee_id": emp_code,
        "full_name": full_name,
        "email": doc["email"],
        "department": doc.get("department", ""),
        "department_id": doc.get("department_id"),
        "designation": doc.get("designation", ""),
        "phone": doc.get("phone", ""),
        "joining_date": doc.get("joining_date"),
        "employment_type": doc.get("employment_type", "Full-Time"),
        "status": doc.get("status", "ACTIVE"),
        "user_id": doc.get("user_id"),
        "created_at": doc.get("created_at"),
    }


def _find_employee_query(emp_id: str) -> dict:
    if ObjectId.is_valid(emp_id):
        return {"$or": [{"_id": ObjectId(emp_id)}, {"employee_code": emp_id}]}
    return {"$or": [{"_id": emp_id}, {"employee_code": emp_id}, {"employee_id": emp_id}]}


async def list_employees(
    db,
    pagination: PaginationParams,
    department: str | None = None,
    emp_status: str | None = None,
    search: str | None = None,
) -> tuple[list[dict], dict]:
    query: dict = {}
    if department:
        query["$or"] = [{"department": department}, {"department_id": department}]
    if emp_status:
        query["status"] = emp_status
    if search:
        pattern = {"$regex": search.strip(), "$options": "i"}
        search_cond = [
            {"full_name": pattern},
            {"email": pattern},
            {"employee_code": pattern},
            {"employee_id": pattern},
            {"department": pattern},
        ]
        if "$or" in query:
            query = {"$and": [{"$or": query["$or"]}, {"$or": search_cond}]}
        else:
            query["$or"] = search_cond

    total = await db["employees"].count_documents(query)
    cursor = (
        db["employees"]
        .find(query)
        .sort("created_at", -1)
        .skip(pagination.skip)
        .limit(pagination.limit)
    )
    items = [_serialize_employee(doc) async for doc in cursor]
    return items, build_meta(pagination.page, pagination.limit, total)


async def get_employee_doc(db, emp_id: str) -> dict:
    doc = await db["employees"].find_one(_find_employee_query(emp_id))
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    return doc


async def create_employee(db, payload, actor_id: str) -> dict:
    code = payload.employee_code.strip().upper()
    email = payload.email.strip().lower()

    if await db["employees"].find_one({"$or": [{"employee_code": code}, {"employee_id": code}]}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Employee code '{code}' already exists",
        )
    if await db["employees"].find_one({"email": email}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An employee with this email already exists",
        )

    now = datetime.now(timezone.utc)
    linked_user_id = None

    if payload.create_user_account:
        if not payload.password:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Password is required when creating a linked user account",
            )
        if await db["users"].find_one({"email": email}):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user account with this email already exists",
            )
        user_res = await db["users"].insert_one(
            {
                "email": email,
                "password_hash": hash_password(payload.password),
                "name": payload.full_name.strip(),
                "role": "EMPLOYEE",
                "employee_id": code,
                "designation": payload.designation,
                "department": payload.department,
                "is_active": True,
                "refresh_token_version": 1,
                "created_at": now,
                "updated_at": now,
                "created_by": actor_id,
            }
        )
        linked_user_id = str(user_res.inserted_id)

    doc = {
        "employee_code": code,
        "employee_id": code,
        "full_name": payload.full_name.strip(),
        "email": email,
        "department": payload.department.strip(),
        "department_id": payload.department_id,
        "designation": payload.designation.strip(),
        "phone": payload.phone.strip(),
        "joining_date": payload.joining_date,
        "employment_type": payload.employment_type,
        "status": "ACTIVE",
        "user_id": linked_user_id,
        "created_at": now,
        "updated_at": now,
        "created_by": actor_id,
    }
    res = await db["employees"].insert_one(doc)
    created = await db["employees"].find_one({"_id": res.inserted_id})
    return _serialize_employee(created)


async def update_employee(db, emp_id: str, payload, actor_id: str) -> dict:
    existing = await get_employee_doc(db, emp_id)
    updates = payload.model_dump(exclude_none=True)
    if updates:
        updates["updated_at"] = datetime.now(timezone.utc)
        updates["updated_by"] = actor_id
        await db["employees"].update_one({"_id": existing["_id"]}, {"$set": updates})

    updated = await db["employees"].find_one({"_id": existing["_id"]})
    return _serialize_employee(updated)


async def update_employee_status(db, emp_id: str, new_status: str, actor_id: str) -> dict:
    existing = await get_employee_doc(db, emp_id)
    now = datetime.now(timezone.utc)
    await db["employees"].update_one(
        {"_id": existing["_id"]},
        {"$set": {"status": new_status, "updated_at": now, "updated_by": actor_id}},
    )

    if existing.get("user_id"):
        is_active = new_status == "ACTIVE"
        user_query = (
            {"_id": ObjectId(existing["user_id"])}
            if ObjectId.is_valid(existing["user_id"])
            else {"_id": existing["user_id"]}
        )
        await db["users"].update_one(
            user_query,
            {"$set": {"is_active": is_active, "updated_at": now, "updated_by": actor_id}},
        )

    updated = await db["employees"].find_one({"_id": existing["_id"]})
    return _serialize_employee(updated)
