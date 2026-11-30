from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class UserSource(StrEnum):
    MANAGE = "MANAGE"
    INTERNAL = "INTERNAL"
    GOOGLE = "GOOGLE"


class UserRole(StrEnum):
    ADMIN = "ADMIN"
    EDUCATOR = "EDUCATOR"
    PROJECT_DEVELOPER = "PROJECT_DEVELOPER"
    SUB_ADMIN = "SUB_ADMIN"
    TEAMMATE = "TEAMMATE"


class SystemPermission(StrEnum):
    CREATE_LESSON = "CREATE_LESSON"
    UPDATE_LESSON = "UPDATE_LESSON"
    DELETE_LESSON = "DELETE_LESSON"
    READ_LESSON = "READ_LESSON"
    MANAGE_LESSON = "MANAGE_LESSON"
    MANAGE_HOMEWORK = "MANAGE_HOMEWORK"
    SUBMIT_HOMEWORK = "SUBMIT_HOMEWORK"
    MANAGE_QUESTION = "MANAGE_QUESTION"

    PLAY_ARENA_GAME = "PLAY_ARENA_GAME"
    PRACTICE_QUESTION = "PRACTICE_QUESTION"

    INTERACT_GENERAL = "INTERACT_GENERAL"
    INTERACT_LESSON = "INTERACT_LESSON"

    ATTEMPT_EXAM = "ATTEMPT_EXAM"
    MANAGE_EXAM = "MANAGE_EXAM"

    MANAGE_TEAM_REGISTRATION = "MANAGE_TEAM_REGISTRATION"
    SUBMIT_HACKATHON_TASK = "SUBMIT_HACKATHON_TASK"
    APPROVE_TEAM_REGISTRATION = "APPROVE_TEAM_REGISTRATION"
    MANAGE_HACKATHON = "MANAGE_HACKATHON"
    MANAGE_HACKATHON_TASK = "MANAGE_HACKATHON_TASK"


_TEAMMATE_PERMISSIONS: set[SystemPermission] = {
    SystemPermission.READ_LESSON,
    SystemPermission.SUBMIT_HOMEWORK,
    SystemPermission.PLAY_ARENA_GAME,
    SystemPermission.PRACTICE_QUESTION,
    SystemPermission.INTERACT_GENERAL,
    SystemPermission.INTERACT_LESSON,
    SystemPermission.ATTEMPT_EXAM,
    SystemPermission.MANAGE_TEAM_REGISTRATION,
    SystemPermission.SUBMIT_HACKATHON_TASK,
}

_EDUCATOR_PERMISSIONS: set[SystemPermission] = _TEAMMATE_PERMISSIONS | {
    SystemPermission.MANAGE_LESSON,
    SystemPermission.CREATE_LESSON,
    SystemPermission.UPDATE_LESSON,
    SystemPermission.DELETE_LESSON,
    SystemPermission.MANAGE_HOMEWORK,
    SystemPermission.MANAGE_QUESTION,
}

_PROJECT_DEVELOPER_PERMISSIONS: set[SystemPermission] = _TEAMMATE_PERMISSIONS | {
    SystemPermission.APPROVE_TEAM_REGISTRATION,
    SystemPermission.MANAGE_HACKATHON,
    SystemPermission.MANAGE_HACKATHON_TASK,
}

_SUB_ADMIN_PERMISSIONS: set[SystemPermission] = _PROJECT_DEVELOPER_PERMISSIONS | {
    SystemPermission.MANAGE_EXAM,
}

_ADMIN_PERMISSIONS: set[SystemPermission] = set(SystemPermission)

ROLE_DEFAULT_PERMISSIONS: dict[UserRole, set[SystemPermission]] = {
    UserRole.TEAMMATE: _TEAMMATE_PERMISSIONS,
    UserRole.EDUCATOR: _EDUCATOR_PERMISSIONS,
    UserRole.PROJECT_DEVELOPER: _PROJECT_DEVELOPER_PERMISSIONS,
    UserRole.SUB_ADMIN: _SUB_ADMIN_PERMISSIONS,
    UserRole.ADMIN: _ADMIN_PERMISSIONS,
}

ROLE_ALIASES: dict[str, UserRole] = {
    "admin": UserRole.ADMIN,
    "administrator": UserRole.ADMIN,
    "educator": UserRole.EDUCATOR,
    "teacher": UserRole.EDUCATOR,
    "mentor": UserRole.TEAMMATE,
    "project_developer": UserRole.PROJECT_DEVELOPER,
    "developer": UserRole.PROJECT_DEVELOPER,
    "sub_admin": UserRole.SUB_ADMIN,
    "subadmin": UserRole.SUB_ADMIN,
    "teammate": UserRole.TEAMMATE,
    "leader": UserRole.TEAMMATE,
    "student": UserRole.TEAMMATE,
    "user": UserRole.TEAMMATE,
}


def normalize_role(role: str | UserRole) -> UserRole | None:
    if isinstance(role, UserRole):
        return role
    key = str(role).strip().lower().replace(" ", "_").replace("-", "_")
    return ROLE_ALIASES.get(key)


def resolve_permissions_for_roles(roles: list[str | UserRole] | None) -> set[str]:
    """Aggregate additive permissions across multiple roles."""
    if not roles:
        return set()

    permissions: set[str] = set()
    for r in roles:
        normalized = normalize_role(r)
        if normalized == UserRole.ADMIN:
            return {p.value for p in SystemPermission}
        if normalized and normalized in ROLE_DEFAULT_PERMISSIONS:
            permissions.update(p.value for p in ROLE_DEFAULT_PERMISSIONS[normalized])

    return permissions


class UserContext(BaseModel):
    """Framework-agnostic authenticated principal context."""

    id: int
    roles: list[str] = Field(default_factory=list)
    permissions: set[str] = Field(default_factory=set)
    user_source: UserSource = UserSource.MANAGE

    @property
    def is_manage_user(self) -> bool:
        return self.user_source == UserSource.MANAGE

    def model_post_init(self, __context: Any) -> None:
        if not self.permissions and self.roles:
            self.permissions = resolve_permissions_for_roles(self.roles)

    def has_any_role(self, *allowed_roles: str | UserRole) -> bool:
        allowed_set = {
            r.value.lower() if isinstance(r, UserRole) else str(r).strip().lower()
            for r in allowed_roles
        }
        for r in self.roles:
            norm = normalize_role(r)
            if norm and norm.value.lower() in allowed_set:
                return True
            if str(r).strip().lower() in allowed_set:
                return True
        return False

    def is_admin(self) -> bool:
        for r in self.roles:
            if normalize_role(r) == UserRole.ADMIN or str(r).strip().lower() == "admin":
                return True
        return False

    def has_permission(self, *required_permissions: SystemPermission | str) -> bool:
        if self.is_admin():
            return True
        check_perms = {
            p.value if isinstance(p, SystemPermission) else str(p)
            for p in required_permissions
        }
        return bool(self.permissions & check_perms)
