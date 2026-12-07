from fastapi import APIRouter, Depends, Query

from app.common.pagination import PaginationParams
from app.common.responses import success_response
from app.core.database import get_db
from app.core.permissions import Role, require_roles
from app.modules.audit_logs.service import list_audit_logs

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])
AdminOnly = require_roles(Role.ADMIN)


@router.get("")
async def get_audit_logs(
    pagination: PaginationParams = Depends(),
    resource: str | None = Query(default=None),
    current_user: dict = Depends(AdminOnly),
    db=Depends(get_db),
):
    items, meta = await list_audit_logs(db, pagination, resource=resource)
    return success_response(data=items, message="Audit logs fetched", meta=meta)
