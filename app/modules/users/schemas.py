from pydantic import BaseModel, EmailStr, Field
from app.core.permissions import Role


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    name: str = Field(min_length=1)
    role: Role = Role.HR
    employee_id: str | None = None
    designation: str = ""
    department: str = ""


class UserUpdate(BaseModel):
    name: str | None = None
    role: Role | None = None
    employee_id: str | None = None
    designation: str | None = None
    department: str | None = None
    password: str | None = Field(default=None, min_length=6)


class UserStatusUpdate(BaseModel):
    is_active: bool
