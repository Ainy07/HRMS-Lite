from pydantic import BaseModel, Field


class ShiftCreate(BaseModel):
    name: str = Field(min_length=2)
    start_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    end_time: str = Field(pattern=r"^\d{2}:\d{2}$")
    grace_period_minutes: int = Field(default=15, ge=0, le=120)
    weekly_offs: list[str] = ["Saturday", "Sunday"]


class ShiftAssignRequest(BaseModel):
    employee_id: str
    shift_id: str
    effective_from: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
