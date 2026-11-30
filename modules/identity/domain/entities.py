from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from core.security.auth_types import UserSource


@dataclass
class UserEntity:
    email: str
    role: str
    google_id: str
    id: int | None = None
    name: str | None = None
    avatar_url: str | None = None
    created_at: datetime | None = None
    roles: list[str] = field(default_factory=list)
    user_source: UserSource = UserSource.INTERNAL

    @property
    def is_manage_user(self) -> bool:
        return self.user_source == UserSource.MANAGE


@dataclass
class AuthSessionEntity:
    id: UUID
    user_id: int
    user_source: str
    expires_at: datetime
    revoked_at: datetime | None = None


@dataclass
class RefreshTokenEntity:
    token_hash: str
    session_id: UUID
    used_at: datetime | None = None


@dataclass(slots=True)
class ManageUserEntity:
    user_id: int
    user_name: str
    email: str
    user_avatar_url: str | None = None


@dataclass(slots=True)
class ManageTeamEntity:
    id: int
    team_name: str
    created_at: datetime
    updated_at: datetime
    member_count: int
    members: list[ManageUserEntity]


@dataclass(slots=True, frozen=True)
class ManageAuthTokens:
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


@dataclass(slots=True)
class ManageUserProfile:
    id: int
    name: str
    email: str
    avatar_url: str | None = None
    role_names: list[str] = field(default_factory=list)
    permissions: list[str] = field(default_factory=list)
