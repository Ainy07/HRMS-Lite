import certifi
from pymongo import AsyncMongoClient, ASCENDING
from app.core.config import get_settings

_client: AsyncMongoClient | None = None


def get_mongo_client() -> AsyncMongoClient:
    global _client
    if _client is None:
        settings = get_settings()
        kwargs: dict = {"serverSelectionTimeoutMS": 5000}
        if settings.MONGO_URL.startswith("mongodb+srv://"):
            kwargs["tlsCAFile"] = certifi.where()
        _client = AsyncMongoClient(settings.MONGO_URL, **kwargs)
    return _client


def get_db():
    settings = get_settings()
    return get_mongo_client()[settings.MONGO_DB_NAME]


async def close_mongo_client() -> None:
    global _client
    if _client is not None:
        await _client.close()
        _client = None


async def ensure_indexes(db) -> None:
    """Create critical MongoDB indexes idempotently without blocking startup."""
    index_specs = [
        ("users", [("email", ASCENDING)], {"unique": True, "name": "uniq_user_email"}),
        (
            "employees",
            [("employee_code", ASCENDING)],
            {"unique": True, "sparse": True, "name": "uniq_emp_code"},
        ),
        ("employees", [("email", ASCENDING)], {"unique": True, "name": "uniq_emp_email"}),
        ("departments", [("code", ASCENDING)], {"unique": True, "name": "uniq_dept_code"}),
        (
            "attendance",
            [("employee_id", ASCENDING), ("date", ASCENDING)],
            {"unique": True, "name": "uniq_att_emp_date"},
        ),
        ("leaves", [("employee_id", ASCENDING), ("status", ASCENDING)], {"name": "idx_leaves_emp_status"}),
        ("notifications", [("recipient_id", ASCENDING), ("created_at", ASCENDING)], {"name": "idx_notif_recipient"}),
        ("audit_logs", [("actor_id", ASCENDING), ("created_at", ASCENDING)], {"name": "idx_audit_actor"}),
    ]
    for coll_name, keys, kwargs in index_specs:
        try:
            await db[coll_name].create_index(keys, **kwargs)
        except Exception as exc:
            print(f"[startup] Index {coll_name}.{kwargs.get('name')} skipped: {exc}")
