from fastapi import APIRouter, Depends

from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, require_roles
from app.modules.audit_logs.service import log_audit
from app.modules.settings.schemas import CompanySettingsUpdate
from app.modules.settings.service import get_company_settings, update_company_settings

router = APIRouter(prefix="/settings", tags=["Settings"])
AdminOnly = require_roles(Role.ADMIN)


@router.get("")
async def read_settings(
    current_user: dict = Depends(AdminOnly),
    db=Depends(get_db),
):
    data = await get_company_settings(db)
    return success_response(data=data, message="Company settings fetched")


@router.patch("")
async def write_settings(
    payload: CompanySettingsUpdate,
    current_user: dict = Depends(AdminOnly),
    db=Depends(get_db),
):
    data = await update_company_settings(db, payload, actor_id=current_user["id"])
    await log_audit(
        db,
        actor_id=current_user["id"],
        actor_email=current_user["email"],
        action="UPDATE_SETTINGS",
        resource="company_settings",
        details="Updated company/attendance/leave settings",
    )
    return success_response(data=data, message="Company settings updated")
