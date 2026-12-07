from pydantic import BaseModel, EmailStr, Field


class EmployeeCreate(BaseModel):
    employee_code: str = Field(min_length=2)
    full_name: str = Field(min_length=2)
    email: EmailStr
    department: str = Field(min_length=1)
    department_id: str | None = None
    designation: str = ""
    phone: str = ""
    joining_date: str | None = None
    employment_type: str = "Full-Time"
    create_user_account: bool = False
    password: str | None = Field(default=None, min_length=6)


class EmployeeUpdate(BaseModel):
    full_name: str | None = None
    department: str | None = None
    department_id: str | None = None
    designation: str | None = None
    phone: str | None = None
    joining_date: str | None = None
    employment_type: str | None = None


class EmployeeStatusUpdate(BaseModel):
    status: str = Field(pattern="^(ACTIVE|INACTIVE)$")
