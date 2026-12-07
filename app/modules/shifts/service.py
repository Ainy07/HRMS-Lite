from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status


def _serialize_shift(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "name": doc["name"],
        "start_time": doc["start_time"],
        "end_time": doc["end_time"],
        "grace_period_minutes": doc.get("grace_period_minutes", 15),
        "weekly_offs": doc.get("weekly_offs", ["Saturday", "Sunday"]),
    }


async def list_shifts(db) -> list[dict]:
    cursor = db["shifts"].find({}).sort("name", 1)
    return [_serialize_shift(doc) async for doc in cursor]


async def create_shift(db, payload, actor_id: str) -> dict:
    now = datetime.now(timezone.utc)
    doc = {
        "name": payload.name.strip(),
        "start_time": payload.start_time,
        "end_time": payload.end_time,
        "grace_period_minutes": payload.grace_period_minutes,
        "weekly_offs": payload.weekly_offs,
        "created_at": now,
        "updated_at": now,
        "created_by": actor_id,
    }
    res = await db["shifts"].insert_one(doc)
    created = await db["shifts"].find_one({"_id": res.inserted_id})
    return _serialize_shift(created)


async def assign_shift(db, payload, actor_id: str) -> dict:
    shift_query = (
        {"_id": ObjectId(payload.shift_id)}
        if ObjectId.is_valid(payload.shift_id)
        else {"_id": payload.shift_id}
    )
    shift = await db["shifts"].find_one(shift_query)
    if not shift:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shift not found")

    now = datetime.now(timezone.utc)
    doc = {
        "employee_id": payload.employee_id,
        "shift_id": str(shift["_id"]),
        "shift_name": shift["name"],
        "effective_from": payload.effective_from,
        "created_at": now,
        "created_by": actor_id,
    }
    res = await db["employee_shifts"].insert_one(doc)
    return {
        "id": str(res.inserted_id),
        "employee_id": doc["employee_id"],
        "shift_id": doc["shift_id"],
        "shift_name": doc["shift_name"],
        "effective_from": doc["effective_from"],
    }


async def seed_default_shifts(db) -> None:
    if await db["shifts"].count_documents({}) == 0:
        now = datetime.now(timezone.utc)
        await db["shifts"].insert_one(
            {
                "name": "General Shift",
                "start_time": "09:30",
                "end_time": "18:30",
                "grace_period_minutes": 15,
                "weekly_offs": ["Saturday", "Sunday"],
                "created_at": now,
                "updated_at": now,
            }
        )
