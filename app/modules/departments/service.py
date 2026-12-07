from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status

from app.common.pagination import PaginationParams, build_meta


def _serialize_department(doc: dict, employee_count: int = 0) -> dict:
    return {
        "id": str(doc["_id"]),
        "name": doc["name"],
        "code": doc["code"],
        "description": doc.get("description", ""),
        "head_employee_id": doc.get("head_employee_id"),
        "is_active": doc.get("is_active", True),
        "employee_count": employee_count,
        "created_at": doc.get("created_at"),
    }


async def list_departments(
    db,
    pagination: PaginationParams,
    search: str | None = None,
    is_active: bool | None = None,
) -> tuple[list[dict], dict]:
    query: dict = {}
    if is_active is not None:
        query["is_active"] = is_active
    if search:
        pattern = {"$regex": search.strip(), "$options": "i"}
        query["$or"] = [{"name": pattern}, {"code": pattern}]

    total = await db["departments"].count_documents(query)
    cursor = (
        db["departments"]
        .find(query)
        .sort("name", 1)
        .skip(pagination.skip)
        .limit(pagination.limit)
    )
    items = []
    async for doc in cursor:
        emp_count = await db["employees"].count_documents(
            {
                "$or": [{"department_id": str(doc["_id"])}, {"department": doc["name"]}],
                "status": {"$ne": "INACTIVE"},
            }
        )
        items.append(_serialize_department(doc, emp_count))
    return items, build_meta(pagination.page, pagination.limit, total)


async def create_department(db, payload, actor_id: str) -> dict:
    code = payload.code.strip().upper()
    if await db["departments"].find_one({"code": code}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Department code '{code}' already exists",
        )

    now = datetime.now(timezone.utc)
    doc = {
        "name": payload.name.strip(),
        "code": code,
        "description": payload.description.strip(),
        "head_employee_id": payload.head_employee_id,
        "is_active": True,
        "created_at": now,
        "updated_at": now,
        "created_by": actor_id,
    }
    res = await db["departments"].insert_one(doc)
    created = await db["departments"].find_one({"_id": res.inserted_id})
    return _serialize_department(created, 0)


async def update_department(db, dept_id: str, payload, actor_id: str) -> dict:
    query = {"_id": ObjectId(dept_id)} if ObjectId.is_valid(dept_id) else {"_id": dept_id}
    existing = await db["departments"].find_one(query)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")

    updates = payload.model_dump(exclude_none=True)
    if "code" in updates:
        new_code = updates["code"].strip().upper()
        if new_code != existing.get("code") and await db["departments"].find_one({"code": new_code}):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Department code '{new_code}' already exists",
            )
        updates["code"] = new_code
    if "name" in updates:
        updates["name"] = updates["name"].strip()
    if "description" in updates:
        updates["description"] = updates["description"].strip()

    if updates:
        updates["updated_at"] = datetime.now(timezone.utc)
        updates["updated_by"] = actor_id
        await db["departments"].update_one(query, {"$set": updates})

    updated = await db["departments"].find_one(query)
    emp_count = await db["employees"].count_documents(
        {
            "$or": [{"department_id": str(updated["_id"])}, {"department": updated["name"]}],
            "status": {"$ne": "INACTIVE"},
        }
    )
    return _serialize_department(updated, emp_count)


async def delete_department(db, dept_id: str) -> dict:
    query = {"_id": ObjectId(dept_id)} if ObjectId.is_valid(dept_id) else {"_id": dept_id}
    existing = await db["departments"].find_one(query)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
    await db["departments"].delete_one(query)
    return _serialize_department(existing, 0)
