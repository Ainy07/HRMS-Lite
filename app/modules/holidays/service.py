from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status


def _serialize_holiday(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "name": doc["name"],
        "date": doc["date"],
        "type": doc.get("type", "PUBLIC"),
    }


async def list_holidays(db) -> list[dict]:
    cursor = db["holidays"].find({}).sort("date", 1)
    return [_serialize_holiday(doc) async for doc in cursor]


async def create_holiday(db, payload, actor_id: str) -> dict:
    if await db["holidays"].find_one({"date": payload.date}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A holiday already exists on {payload.date}",
        )
    now = datetime.now(timezone.utc)
    doc = {
        "name": payload.name.strip(),
        "date": payload.date,
        "type": payload.type,
        "created_at": now,
        "created_by": actor_id,
    }
    res = await db["holidays"].insert_one(doc)
    created = await db["holidays"].find_one({"_id": res.inserted_id})
    return _serialize_holiday(created)


async def delete_holiday(db, holiday_id: str) -> None:
    query = (
        {"_id": ObjectId(holiday_id)}
        if ObjectId.is_valid(holiday_id)
        else {"_id": holiday_id}
    )
    existing = await db["holidays"].find_one(query)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Holiday not found")
    await db["holidays"].delete_one(query)


async def seed_default_holidays(db) -> None:
    if await db["holidays"].count_documents({}) == 0:
        now = datetime.now(timezone.utc)
        for name, dt in [
            ("Christmas Day", "2026-12-25"),
            ("New Year's Day", "2027-01-01"),
            ("Republic Day", "2027-01-26"),
        ]:
            await db["holidays"].insert_one(
                {
                    "name": name,
                    "date": dt,
                    "type": "PUBLIC",
                    "created_at": now,
                }
            )
