from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status

from app.common.responses import success_response
from app.core.config import get_settings
from app.core.database import get_db
from app.core.permissions import get_current_user
from app.modules.auth.schemas import LoginRequest, ProfileUpdateRequest, RefreshRequest, RegisterRequest
from app.modules.auth.service import (
    authenticate_user,
    register_user,
    revoke_user_tokens,
    rotate_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["Auth"])
REFRESH_COOKIE_NAME = "hrms_refresh_token"


def _set_refresh_cookie(response: Response, token: str) -> None:
    import os

    settings = get_settings()
    is_https = settings.COOKIE_SECURE or bool(os.getenv("RAILWAY_ENVIRONMENT"))
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=is_https,
        samesite="none" if is_https else "lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/api/v1/auth",
    )


@router.post("/login")
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db=Depends(get_db),
):
    client_host = request.client.host if request.client else "unknown"
    user, access_token, refresh_token = await authenticate_user(
        db, payload.email, payload.password, client_host
    )
    _set_refresh_cookie(response, refresh_token)
    return success_response(
        data={"access_token": access_token, "token_type": "bearer", "user": user},
        message="Login successful",
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db=Depends(get_db),
):
    client_host = request.client.host if request.client else "unknown"
    user, access_token, refresh_token = await register_user(db, payload, client_host)
    _set_refresh_cookie(response, refresh_token)
    return success_response(
        data={"access_token": access_token, "token_type": "bearer", "user": user},
        message="Account created successfully",
    )


@router.post("/refresh")
async def refresh(
    response: Response,
    body: RefreshRequest | None = None,
    hrms_refresh_token: str | None = Cookie(default=None),
    db=Depends(get_db),
):
    raw_token = hrms_refresh_token or (body.refresh_token if body else None)
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing",
        )
    user, access_token, new_refresh = await rotate_refresh_token(db, raw_token)
    _set_refresh_cookie(response, new_refresh)
    return success_response(
        data={"access_token": access_token, "token_type": "bearer", "user": user},
        message="Token refreshed",
    )


@router.post("/logout")
async def logout(
    response: Response,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    await revoke_user_tokens(db, current_user["id"])
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")
    return success_response(data=None, message="Logged out successfully")


@router.get("/me")
async def me(current_user: dict = Depends(get_current_user)):
    return success_response(data=current_user, message="Current user fetched")


@router.patch("/me")
async def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    updates = {}
    if payload.name and payload.name.strip():
        updates["name"] = payload.name.strip()
    if updates:
        updates["updated_at"] = datetime.now(timezone.utc)
        uid = current_user["id"]
        query = {"_id": ObjectId(uid)} if ObjectId.is_valid(uid) else {"_id": uid}
        await db["users"].update_one(query, {"$set": updates})
        current_user = {**current_user, **updates}
    return success_response(data=current_user, message="Profile updated")
