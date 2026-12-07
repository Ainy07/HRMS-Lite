from fastapi import APIRouter, Depends, status

from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, get_current_user, require_roles
from app.modules.holidays.schemas import HolidayCreate
from app.modules.holidays.service import create_holiday, delete_holiday, list_holidays

router = APIRouter(prefix="/holidays", tags=["Holidays"])
AdminOrHR = require_roles(Role.ADMIN, Role.HR)


@router.get("")
async def get_holidays(
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    items = await list_holidays(db)
    return success_response(data=items, message="Holidays fetched successfully")


@router.post("", status_code=status.HTTP_201_CREATED)
async def add_holiday(
    payload: HolidayCreate,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    holiday = await create_holiday(db, payload, actor_id=current_user["id"])
    return success_response(data=holiday, message="Holiday created successfully")


@router.delete("/{holiday_id}")
async def remove_holiday(
    holiday_id: str,
    current_user: dict = Depends(AdminOrHR),
    db=Depends(get_db),
):
    await delete_holiday(db, holiday_id)
    return success_response(data=None, message="Holiday deleted")
