import dataclasses
from datetime import datetime

from core.utils.datetime_utils import now_utc


@dataclasses.dataclass(frozen=True, kw_only=True)
class DomainEvent:
    """Base immutable domain event."""

    occurred_at: datetime = dataclasses.field(default_factory=now_utc)
