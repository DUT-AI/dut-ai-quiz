"""Core domain-agnostic exception hierarchy."""

from core.exceptions.base import (
    AppException,
    BadRequestException,
    DomainValidationException,
    EntityNotFoundException,
    ForbiddenException,
    InsufficientResourceException,
    NotFoundException,
    ResourceConflictException,
    ServiceUnavailableException,
)

__all__ = [
    "AppException",
    "BadRequestException",
    "DomainValidationException",
    "EntityNotFoundException",
    "ForbiddenException",
    "InsufficientResourceException",
    "NotFoundException",
    "ResourceConflictException",
    "ServiceUnavailableException",
]
