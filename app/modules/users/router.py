from fastapi import APIRouter, Depends, Query, status

from app.common.pagination import PaginationParams
from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, require_roles
from app.modules.audit_logs.service import log_audit
from app.modules.users.schemas import UserCreate, UserStatusUpdate, UserUpdate
from app.modules.users.service import (
    create_user,
    delete_user,
    list_users,
    update_user,
    update_user_status,
)

router = APIRouter(prefix="/users", tags=["Users"])
AdminOnly = require_roles(Role.ADMIN)


@router.get("")
async def get_users(
    pagination: PaginationParams = Depends(),
    role: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    search: str | None = Query(default=None),
    current_user: dict = Depends(AdminOnly),
    db=Depends(get_db),
):
    items, meta = await list_users(db, pagination, role=role, is_active=is_active, search=search)
    return success_response(data=items, message="Users fetched successfully", meta=meta)


@router.post("", status_code=status.HTTP_201_CREATED)
async def add_user(
    payload: UserCreate,
    current_user: dict = Depends(AdminOnly),
    db=Depends(get_db),
):
    user = await create_user(db, payload, actor_id=current_user["id"])
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="CREATE_USER",
        resource="users",
        resource_id=user["id"],
        details=f"Created {user['role']} user {user['email']}",
    )
    return success_response(data=user, message="User created successfully")


@router.patch("/{user_id}")
async def edit_user(
    user_id: str,
    payload: UserUpdate,
    current_user: dict = Depends(AdminOnly),
    db=Depends(get_db),
):
    user = await update_user(db, user_id, payload, actor_id=current_user["id"])
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="UPDATE_USER",
        resource="users",
        resource_id=user["id"],
        details=f"Updated user {user['email']} (role={user['role']})",
    )
    return success_response(data=user, message="User updated successfully")


@router.delete("/{user_id}")
async def remove_user(
    user_id: str,
    current_user: dict = Depends(AdminOnly),
    db=Depends(get_db),
):
    deleted = await delete_user(db, user_id, actor_id=current_user["id"])
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="DELETE_USER",
        resource="users",
        resource_id=deleted["id"],
        details=f"Deleted user {deleted['email']}",
    )
    return success_response(data=None, message="User deleted successfully")


@router.patch("/{user_id}/status")
async def toggle_user_status(
    user_id: str,
    payload: UserStatusUpdate,
    current_user: dict = Depends(AdminOnly),
    db=Depends(get_db),
):
    user = await update_user_status(db, user_id, payload.is_active, actor_id=current_user["id"])
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="UPDATE_USER_STATUS",
        resource="users",
        resource_id=user["id"],
        details=f"Set is_active={user['is_active']} for {user['email']}",
    )
    return success_response(data=user, message="User status updated successfully")
