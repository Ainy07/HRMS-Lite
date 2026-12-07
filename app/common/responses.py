from typing import Any
from pydantic import BaseModel


class Meta(BaseModel):
    page: int = 1
    limit: int = 20
    total: int = 0
    total_pages: int = 0


def success_response(
    data: Any = None,
    message: str = "OK",
    meta: dict | None = None,
) -> dict:
    payload: dict[str, Any] = {
        "success": True,
        "message": message,
        "data": data,
    }
    if meta is not None:
        payload["meta"] = meta
    return payload
