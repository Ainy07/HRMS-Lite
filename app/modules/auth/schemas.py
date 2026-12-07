from pydantic import BaseModel, EmailStr, Field
from app.core.permissions import Role


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2)
    email: EmailStr
    password: str = Field(min_length=6)
    role: Role = Role.EMPLOYEE
    department: str = "General"


class RefreshRequest(BaseModel):
    refresh_token: str | None = None


class ProfileUpdateRequest(BaseModel):
    name: str | None = None


class UserProfileOut(BaseModel):
    id: str
    email: str
    name: str
    role: str
    employee_id: str | None = None
    designation: str | None = None
    department: str | None = None
    is_active: bool = True
