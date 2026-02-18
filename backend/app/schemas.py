from pydantic import BaseModel, Field


class CheckInRequest(BaseModel):
    event_id: str = Field(min_length=1, max_length=128)
    student_id: str = Field(min_length=1, max_length=128)
    device_id: str | None = Field(default=None, max_length=128)


class CheckInResponse(BaseModel):
    status: str
    event_id: str
    student_id: str
    timestamp: str | None
    message: str | None = None


class StatsResponse(BaseModel):
    event_id: str
    total_checked_in: int
    total_roster: int
    absent_count: int


class AbsentResponse(BaseModel):
    event_id: str
    absent_students: list[dict[str, str | None]]
    message: str | None = None


class LastScansResponse(BaseModel):
    event_id: str
    scans: list[dict[str, str | None]]


class CheckedInResponse(BaseModel):
    event_id: str
    checked_in_students: list[dict[str, str | None]]
