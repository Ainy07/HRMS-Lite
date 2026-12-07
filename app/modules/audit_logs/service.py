from datetime import datetime, timezone
from app.common.pagination import PaginationParams, build_meta


def _serialize_audit(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "actor_id": doc["actor_id"],
        "actor_email": doc.get("actor_email", ""),
        "action": doc["action"],
        "resource": doc["resource"],
        "resource_id": doc.get("resource_id", ""),
        "details": doc.get("details", ""),
        "created_at": doc.get("created_at"),
    }


async def log_audit(
    db,
    actor_id: str,
    action: str,
    resource: str,
    resource_id: str = "",
    actor_email: str = "",
    details: str = "",
) -> None:
    await db["audit_logs"].insert_one(
        {
            "actor_id": actor_id,
            "actor_email": actor_email,
            "action": action,
            "resource": resource,
            "resource_id": resource_id,
            "details": details,
            "created_at": datetime.now(timezone.utc),
        }
    )


async def list_audit_logs(
    db,
    pagination: PaginationParams,
    resource: str | None = None,
) -> tuple[list[dict], dict]:
    query: dict = {}
    if resource:
        query["resource"] = resource
    total = await db["audit_logs"].count_documents(query)
    cursor = (
        db["audit_logs"]
        .find(query)
        .sort("created_at", -1)
        .skip(pagination.skip)
        .limit(pagination.limit)
    )
    items = [_serialize_audit(doc) async for doc in cursor]
    return items, build_meta(pagination.page, pagination.limit, total)
