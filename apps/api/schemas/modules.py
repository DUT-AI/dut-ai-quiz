from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from apps.api.schemas.lessons import LessonOut


class ModuleOut(BaseModel):
    """Schema for module output data."""

    id: UUID
    name: str
    description: str
    order: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ModuleDetailOut(ModuleOut):
    """Schema for detailed module output including its lessons."""

    lessons: list[LessonOut] = []
