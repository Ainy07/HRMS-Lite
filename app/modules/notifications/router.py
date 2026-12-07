from fastapi import APIRouter, Depends

from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import get_current_user
from app.modules.notifications.service import (
    list_notifications,
    mark_all_read,
    mark_notification_read,
)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
async def get_notifications(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    items = await list_notifications(db, current_user["id"], current_user.get("employee_id"))
    return success_response(data=items, message="Notifications fetched")


@router.patch("/{notif_id}/read")
async def read_notification(
    notif_id: str,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    item = await mark_notification_read(db, notif_id)
    return success_response(data=item, message="Notification marked as read")


@router.patch("/read-all")
async def read_all_notifications(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    await mark_all_read(db, current_user["id"], current_user.get("employee_id"))
    return success_response(data=None, message="All notifications marked as read")
