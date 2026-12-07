from pydantic import BaseModel, Field


class LeaveApplyRequest(BaseModel):
    leave_type: str = Field(pattern="^(CASUAL|SICK|EARNED)$")
    start_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    reason: str = Field(min_length=3)


class LeaveDecisionRequest(BaseModel):
    review_note: str = ""
