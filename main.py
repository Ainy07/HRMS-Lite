from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.common.exceptions import register_exception_handlers
from app.core.config import get_settings
from app.core.database import close_mongo_client, ensure_indexes, get_db
from app.core.middleware import RequestLoggingMiddleware
from app.modules.auth.router import router as auth_router
from app.modules.auth.service import seed_demo_users
from app.modules.users.router import router as users_router
from app.modules.employees.router import router as employees_router
from app.modules.departments.router import router as departments_router
from app.modules.attendance.router import router as attendance_router
from app.modules.leaves.router import router as leaves_router
from app.modules.shifts.router import router as shifts_router
from app.modules.shifts.service import seed_default_shifts
from app.modules.holidays.router import router as holidays_router
from app.modules.holidays.service import seed_default_holidays
from app.modules.dashboard.router import router as dashboard_router
from app.modules.reports.router import router as reports_router
from app.modules.notifications.router import router as notifications_router
from app.modules.audit_logs.router import router as audit_logs_router
from app.modules.settings.router import router as settings_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    import os

    if os.getenv("TESTING") != "1":
        db = get_db()
        for step_name, fn in [
            ("ensure_indexes", ensure_indexes),
            ("seed_demo_users", seed_demo_users),
            ("seed_default_shifts", seed_default_shifts),
            ("seed_default_holidays", seed_default_holidays),
        ]:
            try:
                await fn(db)
            except Exception as exc:
                print(f"[startup] {step_name} skipped/warn: {exc}")
    yield
    await close_mongo_client()


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.PROJECT_NAME,
        version="2.0.0",
        lifespan=lifespan,
    )

    application.add_middleware(RequestLoggingMiddleware)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(application)

    @application.get("/health")
    async def health():
        db_status = "ok"
        try:
            db = get_db()
            await db.command("ping")
        except Exception as exc:
            db_status = f"error:{type(exc).__name__}"
        return {"success": True, "status": "ok", "db": db_status}

    application.include_router(auth_router, prefix=settings.API_V1_PREFIX)
    application.include_router(users_router, prefix=settings.API_V1_PREFIX)
    application.include_router(employees_router, prefix=settings.API_V1_PREFIX)
    application.include_router(departments_router, prefix=settings.API_V1_PREFIX)
    application.include_router(attendance_router, prefix=settings.API_V1_PREFIX)
    application.include_router(leaves_router, prefix=settings.API_V1_PREFIX)
    application.include_router(shifts_router, prefix=settings.API_V1_PREFIX)
    application.include_router(holidays_router, prefix=settings.API_V1_PREFIX)
    application.include_router(dashboard_router, prefix=settings.API_V1_PREFIX)
    application.include_router(reports_router, prefix=settings.API_V1_PREFIX)
    application.include_router(notifications_router, prefix=settings.API_V1_PREFIX)
    application.include_router(audit_logs_router, prefix=settings.API_V1_PREFIX)
    application.include_router(settings_router, prefix=settings.API_V1_PREFIX)

    return application


app = create_app()
