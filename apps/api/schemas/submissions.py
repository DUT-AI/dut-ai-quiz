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


class PresignURLInfo(BaseModel):
    upload_url: str
    s3_key: str
    download_url: str


class PresignSubmitOut(BaseModel):
    submission_id: UUID
    script: PresignURLInfo
    model: PresignURLInfo | None = None


class SubmitTaskIn(BaseModel):
    submission_id: UUID
