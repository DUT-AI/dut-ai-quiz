from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from modules.hackathon.domain.entities import SubmissionStatus


class SubmissionOut(BaseModel):
    id: UUID
    task_id: UUID
    user_id: int
    team_id: UUID | None = None
    script_url: str
    model_url: str | None = None
    status: SubmissionStatus
    score: float | None = None
    error_message: str | None = None
    logs: str | None = None
    created_at: datetime
    updated_at: datetime | None = None

    class Config:
        from_attributes = True


class PresignSubmitIn(BaseModel):
    script_filename: str
    model_filename: str | None = None


class SubmitTaskIn(BaseModel):
    submission_id: UUID
