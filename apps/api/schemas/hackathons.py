from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from modules.hackathon.application.dtos.hackathon import ParticipationMode
from modules.hackathon.domain.entities import MetricType, RegistrationStatus


class HackathonOut(BaseModel):
    id: UUID
    name: str
    description: str
    rules: str
    start_time: datetime | None
    end_time: datetime | None
    participation_mode: ParticipationMode
    max_team_members: int
    created_by: int

    model_config = {"from_attributes": True}


class HackathonTaskOut(BaseModel):
    id: UUID
    hackathon_id: UUID
    name: str
    problem_description_md: str
    private_test_url: str
    public_test_url: str
    metric_type: MetricType
    max_submissions: int
    created_at: datetime
    updated_at: datetime | None

    model_config = {"from_attributes": True}


class TeamMemberOut(BaseModel):
    id: int
    name: str
    email: str
    avatar_url: str | None = None

    model_config = {"from_attributes": True}


class HackathonTeamOut(BaseModel):
    id: UUID
    hackathon_id: UUID
    name: str
    code: str
    leader_id: int
    member_ids: list[int]
    members: list[TeamMemberOut] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class HackathonRegistrationOut(BaseModel):
    id: UUID
    hackathon_id: UUID
    user_id: int | None
    team_id: UUID | None
    status: RegistrationStatus
    registered_at: datetime
    reviewed_by: int | None = None
    rejection_reason: str | None = None

    team: HackathonTeamOut | None = None
    user: TeamMemberOut | None = None

    model_config = {"from_attributes": True}


class HackathonTeamCreate(BaseModel):
    name: str


class JoinTeamInput(BaseModel):
    code: str


class LeaveTeamInput(BaseModel):
    new_leader_id: int | None = None


class ReviewRegistrationInput(BaseModel):
    status: RegistrationStatus
    rejection_reason: str | None = None
