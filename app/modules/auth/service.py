import uuid
from datetime import datetime, timezone
from bson import ObjectId
from fastapi import HTTPException, status

from app.core.security import (
    check_login_rate_limit,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def _serialize_user(user: dict) -> dict:
    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "name": user.get("name", ""),
        "role": user["role"],
        "employee_id": user.get("employee_id"),
        "designation": user.get("designation", ""),
        "department": user.get("department", ""),
        "is_active": user.get("is_active", True),
    }


async def authenticate_user(db, email: str, password: str, client_key: str) -> tuple[dict, str, str]:
    normalized_email = email.strip().lower()
    check_login_rate_limit(f"{client_key}:{normalized_email}")

    user = await db["users"].find_one({"email": normalized_email})
    if not user or not verify_password(password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated",
        )

    user_id = str(user["_id"])
    version = int(user.get("refresh_token_version", 1))
    access_token = create_access_token(
        subject=user_id,
        role=user["role"],
        employee_id=user.get("employee_id"),
    )
    refresh_token = create_refresh_token(subject=user_id, version=version)
    return _serialize_user(user), access_token, refresh_token


async def register_user(db, payload, client_key: str) -> tuple[dict, str, str]:
    normalized_email = payload.email.strip().lower()
    check_login_rate_limit(f"reg:{client_key}:{normalized_email}")

    if await db["users"].find_one({"email": normalized_email}):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    now = datetime.now(timezone.utc)
    emp_code = f"EMP-{uuid.uuid4().hex[:5].upper()}"
    doc = {
        "email": normalized_email,
        "password_hash": hash_password(payload.password),
        "name": payload.name.strip(),
        "role": payload.role.value,
        "employee_id": emp_code,
        "designation": payload.role.value.title(),
        "department": (payload.department or "General").strip(),
        "is_active": True,
        "refresh_token_version": 1,
        "created_at": now,
        "updated_at": now,
    }
    res = await db["users"].insert_one(doc)
    created = await db["users"].find_one({"_id": res.inserted_id})

    if not await db["employees"].find_one({"email": normalized_email}):
        await db["employees"].insert_one(
            {
                "employee_code": emp_code,
                "employee_id": emp_code,
                "full_name": doc["name"],
                "email": normalized_email,
                "department": doc["department"],
                "designation": doc["designation"],
                "employment_type": "Full-Time",
                "status": "ACTIVE",
                "user_id": str(res.inserted_id),
                "created_at": now,
                "updated_at": now,
            }
        )

    user_id = str(created["_id"])
    access_token = create_access_token(
        subject=user_id,
        role=created["role"],
        employee_id=created.get("employee_id"),
    )
    refresh_token = create_refresh_token(subject=user_id, version=1)
    return _serialize_user(created), access_token, refresh_token


async def rotate_refresh_token(db, raw_refresh_token: str) -> tuple[dict, str, str]:
    payload = decode_token(raw_refresh_token, expected_type="refresh")
    user_id = payload.get("sub")
    token_ver = payload.get("ver")

    query = {"_id": ObjectId(user_id)} if ObjectId.is_valid(user_id) else {"_id": user_id}
    user = await db["users"].find_one(query)
    if not user or not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    current_ver = int(user.get("refresh_token_version", 1))
    if token_ver != current_ver:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked",
        )

    next_ver = current_ver + 1
    await db["users"].update_one(
        query,
        {"$set": {"refresh_token_version": next_ver, "updated_at": datetime.now(timezone.utc)}},
    )

    access_token = create_access_token(
        subject=str(user["_id"]),
        role=user["role"],
        employee_id=user.get("employee_id"),
    )
    new_refresh = create_refresh_token(subject=str(user["_id"]), version=next_ver)
    return _serialize_user(user), access_token, new_refresh


async def revoke_user_tokens(db, user_id: str) -> None:
    query = {"_id": ObjectId(user_id)} if ObjectId.is_valid(user_id) else {"_id": user_id}
    await db["users"].update_one(
        query,
        {"$inc": {"refresh_token_version": 1}, "$set": {"updated_at": datetime.now(timezone.utc)}},
    )


async def seed_demo_users(db) -> None:
    """Seed default Admin, HR, and Employee accounts if missing."""
    now = datetime.now(timezone.utc)
    defaults = [
        {
            "email": "admin@hrmslite.io",
            "password": "Admin@123",
            "name": "Aarav Mehta",
            "role": "ADMIN",
            "employee_id": "EMP001",
            "designation": "System Administrator",
            "department": "Executive",
        },
        {
            "email": "hr@hrmslite.io",
            "password": "Hr@123",
            "name": "Priya Nair",
            "role": "HR",
            "employee_id": "EMP004",
            "designation": "HR Operations Lead",
            "department": "Human Resources",
        },
        {
            "email": "rahul@hrmslite.io",
            "password": "Employee@123",
            "name": "Rahul Sharma",
            "role": "EMPLOYEE",
            "employee_id": "EMP012",
            "designation": "Backend Developer",
            "department": "Engineering",
        },
    ]

    for item in defaults:
        existing = await db["users"].find_one({"email": item["email"]})
        if not existing:
            await db["users"].insert_one(
                {
                    "email": item["email"],
                    "password_hash": hash_password(item["password"]),
                    "name": item["name"],
                    "role": item["role"],
                    "employee_id": item["employee_id"],
                    "designation": item["designation"],
                    "department": item["department"],
                    "is_active": True,
                    "refresh_token_version": 1,
                    "created_at": now,
                    "updated_at": now,
                }
            )
