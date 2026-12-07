from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status


def _serialize_notification(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "recipient_id": doc["recipient_id"],
        "type": doc.get("type", "INFO"),
        "title": doc.get("title", "Notification"),
        "message": doc["message"],
        "read_at": doc.get("read_at"),
        "created_at": doc.get("created_at"),
    }


async def create_notification(
    db,
    recipient_id: str,
    title: str,
    message: str,
    notif_type: str = "INFO",
) -> None:
    now = datetime.now(timezone.utc)
    await db["notifications"].insert_one(
        {
            "recipient_id": recipient_id,
            "type": notif_type,
            "title": title,
            "message": message,
            "read_at": None,
            "created_at": now,
        }
    )


async def list_notifications(db, user_id: str, employee_id: str | None = None) -> list[dict]:
    recipients = [user_id, "ALL"]
    if employee_id:
        recipients.append(employee_id)
    cursor = (
        db["notifications"]
        .find({"recipient_id": {"$in": recipients}})
        .sort("created_at", -1)
        .limit(30)
    )
    return [_serialize_notification(doc) async for doc in cursor]


async def mark_notification_read(db, notif_id: str) -> dict:
    query = {"_id": ObjectId(notif_id)} if ObjectId.is_valid(notif_id) else {"_id": notif_id}
    existing = await db["notifications"].find_one(query)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    now = datetime.now(timezone.utc)
    await db["notifications"].update_one(query, {"$set": {"read_at": now.isoformat()}})
    updated = await db["notifications"].find_one(query)
    return _serialize_notification(updated)


async def mark_all_read(db, user_id: str, employee_id: str | None = None) -> None:
    recipients = [user_id, "ALL"]
    if employee_id:
        recipients.append(employee_id)
    now = datetime.now(timezone.utc).isoformat()
    async for doc in db["notifications"].find({"recipient_id": {"$in": recipients}}):
        if not doc.get("read_at"):
            await db["notifications"].update_one({"_id": doc["_id"]}, {"$set": {"read_at": now}})
