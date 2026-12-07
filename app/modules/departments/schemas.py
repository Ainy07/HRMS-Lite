from pydantic import BaseModel, Field


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2)
    code: str = Field(min_length=2, max_length=16)
    description: str = ""
    head_employee_id: str | None = None


class DepartmentUpdate(BaseModel):
    name: str | None = None
    code: str | None = Field(default=None, min_length=2, max_length=16)
    description: str | None = None
    head_employee_id: str | None = None
    is_active: bool | None = None
