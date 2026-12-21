from datetime import UTC, datetime, timedelta, timezone

# Vietnam uses ICT (UTC+7)
VIETNAM_TZ = timezone(timedelta(hours=7))


def now_utc() -> datetime:
    """Return the current timezone-aware datetime in UTC."""
    return datetime.now(UTC)


def now_ict() -> datetime:
    """Return the current naive datetime in Vietnam time (ICT)."""
    return datetime.now(VIETNAM_TZ).replace(tzinfo=None)


def utc_to_ict(dt: datetime) -> datetime:
    """Convert a UTC datetime to ICT. If naive, assume it is already ICT."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=VIETNAM_TZ)
    return dt.astimezone(VIETNAM_TZ)


def ict_to_utc(dt: datetime) -> datetime:
    """Convert a datetime to timezone-aware UTC. If naive, assume it is ICT (UTC+7)."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=VIETNAM_TZ)
    return dt.astimezone(UTC)
