from datetime import datetime, timezone

DEFAULT_SETTINGS = {
    "key": "company_settings",
    "company_name": "HRMS Lite Corp",
    "timezone": "Asia/Kolkata",
    "shift_start_time": "09:30",
    "grace_period_minutes": 15,
    "casual_leave_quota": 12,
    "sick_leave_quota": 8,
    "earned_leave_quota": 15,
}


def _serialize_settings(doc: dict) -> dict:
    return {
        "company_name": doc.get("company_name", DEFAULT_SETTINGS["company_name"]),
        "timezone": doc.get("timezone", DEFAULT_SETTINGS["timezone"]),
        "shift_start_time": doc.get("shift_start_time", DEFAULT_SETTINGS["shift_start_time"]),
        "grace_period_minutes": doc.get("grace_period_minutes", DEFAULT_SETTINGS["grace_period_minutes"]),
        "casual_leave_quota": doc.get("casual_leave_quota", DEFAULT_SETTINGS["casual_leave_quota"]),
        "sick_leave_quota": doc.get("sick_leave_quota", DEFAULT_SETTINGS["sick_leave_quota"]),
        "earned_leave_quota": doc.get("earned_leave_quota", DEFAULT_SETTINGS["earned_leave_quota"]),
    }


async def get_company_settings(db) -> dict:
    doc = await db["company_settings"].find_one({"key": "company_settings"})
    if not doc:
        now = datetime.now(timezone.utc)
        doc = {**DEFAULT_SETTINGS, "created_at": now, "updated_at": now}
        await db["company_settings"].insert_one(doc)
    return _serialize_settings(doc)


async def update_company_settings(db, payload, actor_id: str) -> dict:
    await get_company_settings(db)
    updates = payload.model_dump(exclude_none=True)
    if updates:
        updates["updated_at"] = datetime.now(timezone.utc)
        updates["updated_by"] = actor_id
        await db["company_settings"].update_one({"key": "company_settings"}, {"$set": updates})
    updated = await db["company_settings"].find_one({"key": "company_settings"})
    return _serialize_settings(updated)
