import dataclasses
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from core.utils import now_utc


class ParticipationMode(StrEnum):
    INDIVIDUAL = "individual"
    TEAM = "team"
    BOTH = "both"


class MetricType(StrEnum):
    RMSE = "rmse"
    F1_SCORE = "f1_score"
    ACCURACY = "accuracy"


@dataclasses.dataclass(slots=True)
class HackathonEntity:
    id: UUID
    name: str
    description: str
    rules: str
    start_time: datetime | None
    end_time: datetime | None
    participation_mode: ParticipationMode
    created_by: int
    created_at: datetime
    max_team_members: int = 5
    updated_at: datetime | None = None

    def is_registration_open(self) -> bool:
        if not self.start_time:
            return True
        return now_utc() < self.start_time


@dataclasses.dataclass(slots=True)
class HackathonTaskEntity:
    id: UUID
    hackathon_id: UUID
    name: str
    problem_description_md: str
    private_test_url: str
    public_test_url: str
    metric_type: MetricType
    max_submissions: int
    created_at: datetime
    updated_at: datetime | None = None


class RegistrationStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


@dataclasses.dataclass(slots=True)
class HackathonTeamEntity:
    id: UUID
    hackathon_id: UUID
    name: str
    code: str
    leader_id: int
    member_ids: list[int]
    created_at: datetime


@dataclasses.dataclass(slots=True)
class HackathonRegistrationEntity:
    id: UUID
    hackathon_id: UUID
    user_id: int | None
    team_id: UUID | None
    status: RegistrationStatus
    registered_at: datetime
    reviewed_by: int | None = None
    rejection_reason: str | None = None


class SubmissionStatus(StrEnum):
    UPLOADING = "UPLOADING"
    EXTRACTING = "EXTRACTING"
    RUNNING = "RUNNING"
    EVALUATING = "EVALUATING"
    PUBLISHED = "PUBLISHED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


@dataclasses.dataclass(slots=True)
class HackathonSubmissionEntity:
    id: UUID
    task_id: UUID
    user_id: int
    script_url: str
    status: SubmissionStatus
    created_at: datetime
    team_id: UUID | None = None
    model_url: str | None = None
    public_score: float | None = None
    private_score: float | None = None
    inference_time: float | None = None
    error_message: str | None = None
    logs: str | None = None
    updated_at: datetime | None = None

    @property
    def score(self) -> float | None:
        return self.public_score
