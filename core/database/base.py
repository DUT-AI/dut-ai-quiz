from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Shared SQLAlchemy DeclarativeBase for all domain ORM models."""

    type_annotation_map = {
        datetime: DateTime(timezone=True),
    }
