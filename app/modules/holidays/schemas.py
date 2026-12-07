from pydantic import BaseModel, Field


class HolidayCreate(BaseModel):
    name: str = Field(min_length=2)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    type: str = "PUBLIC"
