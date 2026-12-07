from pydantic import BaseModel, Field


class CheckInRequest(BaseModel):
    employee_id: str | None = None
    notes: str = ""


class CheckOutRequest(BaseModel):
    employee_id: str | None = None


class MarkAttendanceRequest(BaseModel):
    employee_id: str
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    status: str = Field(pattern="^(PRESENT|ABSENT|HALF_DAY|LATE|ON_LEAVE|HOLIDAY|WEEKLY_OFF)$")
    notes: str = ""


class CorrectionRequestCreate(BaseModel):
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    requested_status: str = Field(pattern="^(PRESENT|HALF_DAY|ON_LEAVE)$")
    reason: str = Field(min_length=3)


class CorrectionDecision(BaseModel):
    status: str = Field(pattern="^(APPROVED|REJECTED)$")
    review_note: str = ""
