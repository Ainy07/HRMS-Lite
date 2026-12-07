from pydantic import BaseModel, Field


class CompanySettingsUpdate(BaseModel):
    company_name: str | None = None
    timezone: str | None = None
    shift_start_time: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    grace_period_minutes: int | None = Field(default=None, ge=0, le=120)
    casual_leave_quota: int | None = Field(default=None, ge=0, le=60)
    sick_leave_quota: int | None = Field(default=None, ge=0, le=60)
    earned_leave_quota: int | None = Field(default=None, ge=0, le=60)
