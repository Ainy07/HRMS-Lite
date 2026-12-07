from enum import Enum
from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.database import get_db
from app.core.security import decode_token


class Role(str, Enum):
    ADMIN = "ADMIN"
    HR = "HR"
    EMPLOYEE = "EMPLOYEE"


_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db=Depends(get_db),
) -> dict:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided",
        )

    payload = decode_token(credentials.credentials, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )

    query = {"_id": ObjectId(user_id)} if ObjectId.is_valid(user_id) else {"_id": user_id}
    user = await db["users"].find_one(query)
    if not user or not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or not found",
        )

    return {
        "id": str(user["_id"]),
        "email": user["email"],
        "name": user.get("name", ""),
        "role": user["role"],
        "employee_id": user.get("employee_id"),
        "is_active": user.get("is_active", True),
        "permissions": user.get("permissions", {}),
    }


def require_roles(*allowed_roles: Role):
    allowed = {r.value for r in allowed_roles}

    async def _dependency(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user["role"] not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user['role']}' is not authorized for this action",
            )
        return current_user

    return _dependency


def resolve_user_employee_id(user: dict) -> str:
    """Return linked employee_id or a stable user-derived identifier for self-service."""
    emp_id = (user.get("employee_id") or "").strip()
    if emp_id:
        return emp_id
    return f"USR-{str(user['id'])[-6:].upper()}"


def enforce_employee_ownership(current_user: dict, target_employee: dict) -> None:
    """Admins and HR can access any employee; Employees can only access their own record."""
    if current_user["role"] in (Role.ADMIN.value, Role.HR.value):
        return
    own_emp_id = current_user.get("employee_id")
    target_ids = {str(target_employee.get("_id", "")), target_employee.get("employee_code", "")}
    if not own_emp_id or own_emp_id not in target_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only access your own employee record",
        )
