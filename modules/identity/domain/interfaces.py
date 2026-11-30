from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Protocol
from uuid import UUID

from modules.identity.domain.entities import (
    AuthSessionEntity,
    ManageAuthTokens,
    ManageTeamEntity,
    ManageUserEntity,
    ManageUserProfile,
    RefreshTokenEntity,
    UserEntity,
)


class IUserRepository(Protocol):
    async def get_by_id(self, user_id: int) -> UserEntity | None: ...

    async def get_by_email(self, email: str) -> UserEntity | None: ...

    async def add(self, entity: UserEntity) -> UserEntity: ...

    async def update(self, entity: UserEntity) -> UserEntity: ...

    async def list_all(self) -> list[UserEntity]: ...

    async def flush(self) -> None: ...


class IAuthSessionRepository(Protocol):
    async def add(self, session: AuthSessionEntity, token_hash: str) -> None: ...

    async def lock_by_token(
        self, token_hash: str
    ) -> tuple[AuthSessionEntity, RefreshTokenEntity] | None: ...

    async def rotate(self, token_hash: str, new_hash: str, now: datetime) -> None: ...

    async def revoke(self, session_id: UUID, now: datetime) -> None: ...

    async def commit(self) -> None: ...


class ITokenService(Protocol):
    @property
    def access_lifetime(self) -> timedelta: ...

    @property
    def refresh_lifetime(self) -> timedelta: ...

    def create_access(self, claims: dict[str, Any], expires_at: datetime) -> str: ...

    def create_refresh(self) -> str: ...

    def hash_refresh(self, token: str) -> str: ...


class IManageService(ABC):
    @abstractmethod
    async def get_teams(self) -> list[ManageTeamEntity]:
        pass

    @abstractmethod
    async def get_users(self) -> list[ManageUserEntity]:
        pass

    @abstractmethod
    async def login(self, payload_dict: dict) -> ManageAuthTokens | None:
        pass

    @abstractmethod
    async def get_own_profile(
        self, dut_ai_user_access_token: str
    ) -> ManageUserProfile | None:
        pass

    @abstractmethod
    async def get_profile(self, user_id: int) -> ManageUserProfile | None:
        pass

    @abstractmethod
    async def find_user_by_email(self, email: str) -> list[ManageUserProfile]:
        pass


class IDUTAIManageCache(Protocol):
    async def get_teams(self) -> list[ManageTeamEntity] | None: ...

    async def set_teams(self, data: list[ManageTeamEntity]) -> None: ...

    async def get_users(self) -> list[ManageUserEntity] | None: ...

    async def set_users(self, data: list[ManageUserEntity]) -> None: ...


class IProfileCache(Protocol):
    async def get(self, token: str) -> dict[str, Any] | None: ...

    async def set(self, token: str, profile: dict[str, Any]) -> None: ...

    async def delete(self, token: str) -> None: ...


class IGoogleOAuthClient(Protocol):
    def get_authorization_url(self) -> str: ...

    async def exchange_code(self, code: str) -> str | None: ...

    async def get_user_info(self, access_token: str) -> dict | None: ...
