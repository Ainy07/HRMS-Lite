from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status

from app.common.pagination import PaginationParams, build_meta
from app.core.security import hash_password


def _serialize_user(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "email": doc["email"],
        "name": doc.get("name", ""),
        "role": doc["role"],
        "employee_id": doc.get("employee_id"),
        "designation": doc.get("designation", ""),
        "department": doc.get("department", ""),
        "is_active": doc.get("is_active", True),
        "created_at": doc.get("created_at"),
    }


async def list_users(
    db,
    pagination: PaginationParams,
    role: str | None = None,
    is_active: bool | None = None,
    search: str | None = None,
) -> tuple[list[dict], dict]:
    query: dict = {}
    if role:
        query["role"] = role
    if is_active is not None:
        query["is_active"] = is_active
    if search:
        pattern = {"$regex": search.strip(), "$options": "i"}
        query["$or"] = [{"email": pattern}, {"name": pattern}, {"employee_id": pattern}]

    total = await db["users"].count_documents(query)
    cursor = (
        db["users"]
        .find(query, {"password_hash": 0})
        .sort("created_at", -1)
        .skip(pagination.skip)
        .limit(pagination.limit)
    )
    items = [_serialize_user(doc) async for doc in cursor]
    return items, build_meta(pagination.page, pagination.limit, total)


async def create_user(db, payload, actor_id: str) -> dict:
    email = payload.email.strip().lower()
    if await db["users"].find_one({"email": email}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        )

    now = datetime.now(timezone.utc)
    doc = {
        "email": email,
        "password_hash": hash_password(payload.password),
        "name": payload.name.strip(),
        "role": payload.role.value,
        "employee_id": payload.employee_id,
        "designation": payload.designation,
        "department": payload.department,
        "is_active": True,
        "refresh_token_version": 1,
        "created_at": now,
        "updated_at": now,
        "created_by": actor_id,
    }
    res = await db["users"].insert_one(doc)
    created = await db["users"].find_one({"_id": res.inserted_id})
    return _serialize_user(created)


async def update_user(db, user_id: str, payload, actor_id: str) -> dict:
    query = {"_id": ObjectId(user_id)} if ObjectId.is_valid(user_id) else {"_id": user_id}
    existing = await db["users"].find_one(query)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    updates = payload.model_dump(exclude_none=True)
    if "role" in updates and hasattr(updates["role"], "value"):
        updates["role"] = updates["role"].value
    if "password" in updates:
        raw_pw = updates.pop("password")
        if raw_pw:
            updates["password_hash"] = hash_password(raw_pw)
    if updates:
        updates["updated_at"] = datetime.now(timezone.utc)
        updates["updated_by"] = actor_id
        await db["users"].update_one(query, {"$set": updates})

    updated = await db["users"].find_one(query)
    return _serialize_user(updated)


async def delete_user(db, user_id: str, actor_id: str) -> dict:
    if user_id == actor_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own active account",
        )
    query = {"_id": ObjectId(user_id)} if ObjectId.is_valid(user_id) else {"_id": user_id}
    existing = await db["users"].find_one(query)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    await db["users"].delete_one(query)
    return _serialize_user(existing)


async def update_user_status(db, user_id: str, is_active: bool, actor_id: str) -> dict:
    query = {"_id": ObjectId(user_id)} if ObjectId.is_valid(user_id) else {"_id": user_id}
    existing = await db["users"].find_one(query)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    update_ops: dict = {
        "$set": {
            "is_active": is_active,
            "updated_at": datetime.now(timezone.utc),
            "updated_by": actor_id,
        }
    }
    if not is_active:
        update_ops["$inc"] = {"refresh_token_version": 1}

    await db["users"].update_one(query, update_ops)
    updated = await db["users"].find_one(query)
    return _serialize_user(updated)
