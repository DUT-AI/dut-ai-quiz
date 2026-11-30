from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, field_validator

from modules.hackathon.domain.entities import MetricType, RegistrationStatus
from modules.identity.application.dtos import UserOut

ParticipationMode = Literal["individual", "team", "both"]


class HackathonCreate(BaseModel):
    name: str
    description: str = ""
    rules: str = ""
    start_time: datetime | None = None
    end_time: datetime | None = None
    participation_mode: ParticipationMode = "both"
    max_team_members: int = 5


class HackathonUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    rules: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    participation_mode: ParticipationMode | None = None
    max_team_members: int | None = None


class HackathonTaskCreate(BaseModel):
    name: str
    problem_description_md: str
    private_test_url: str
    public_test_url: str
    metric_type: MetricType
    max_submissions: int

    @field_validator("metric_type", mode="before")
    @classmethod
    def normalize_metric_type(cls, value):
        if isinstance(value, MetricType):
            return value
        if isinstance(value, str):
            normalized = value.strip()
            if not normalized:
                raise ValueError("metric_type must not be empty")
            for member in MetricType:
                if (
                    normalized.lower() == member.value.lower()
                    or normalized.upper() == member.name.upper()
                ):
                    return member
        return value


class HackathonTaskUpdate(BaseModel):
    name: str | None = None
    problem_description_md: str | None = None
    private_test_url: str | None = None
    public_test_url: str | None = None
    metric_type: MetricType | None = None
    max_submissions: int | None = None

    @field_validator("metric_type", mode="before")
    @classmethod
    def normalize_metric_type(cls, value):
        if value is None or isinstance(value, MetricType):
            return value
        if isinstance(value, str):
            normalized = value.strip()
            if not normalized:
                raise ValueError("metric_type must not be empty")
            for member in MetricType:
                if (
                    normalized.lower() == member.value.lower()
                    or normalized.upper() == member.name.upper()
                ):
                    return member
        return value


class PresignURLInfo(BaseModel):
    upload_url: str
    s3_key: str
    download_url: str


class PresignSubmitOut(BaseModel):
    submission_id: UUID
    script: PresignURLInfo
    model: PresignURLInfo | None = None


class HackathonTeamOutDTO(BaseModel):
    id: UUID
    hackathon_id: UUID
    name: str
    code: str
    leader_id: int
    member_ids: list[int]
    members: list[UserOut] = []
    created_at: datetime


class HackathonRegistrationOutDTO(BaseModel):
    id: UUID
    hackathon_id: UUID
    user_id: int | None = None
    team_id: UUID | None = None
    status: RegistrationStatus
    registered_at: datetime
    reviewed_by: int | None = None
    rejection_reason: str | None = None

    team: HackathonTeamOutDTO | None = None
    user: UserOut | None = None


class HackathonRegistrationStatusOutDTO(BaseModel):
    is_registered: bool
    registration: HackathonRegistrationOutDTO | None = None
    team: HackathonTeamOutDTO | None = None
