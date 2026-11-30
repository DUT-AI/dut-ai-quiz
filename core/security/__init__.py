"""Core security primitives: JWT handling and RBAC/identity context types."""

from core.security.auth_types import (
    ROLE_ALIASES,
    ROLE_DEFAULT_PERMISSIONS,
    SystemPermission,
    UserContext,
    UserRole,
    UserSource,
    normalize_role,
    resolve_permissions_for_roles,
)
from core.security.jwt import create_access_token, decode_access_token

__all__ = [
    "ROLE_ALIASES",
    "ROLE_DEFAULT_PERMISSIONS",
    "SystemPermission",
    "UserContext",
    "UserRole",
    "UserSource",
    "create_access_token",
    "decode_access_token",
    "normalize_role",
    "resolve_permissions_for_roles",
]
