from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from modules.assessment.domain.value_objects import ExamAccessScope


class ExamOut(BaseModel):
    id: UUID
    title: str
    description: str
    start_time: datetime | None
    end_time: datetime | None
    duration_minutes: int
    max_attempts: int
    is_published: bool
    created_by: int
    participant_ids: list[int]
    access_scope: ExamAccessScope = ExamAccessScope.PUBLIC
    show_answers: bool

    model_config = {"from_attributes": True}


class ExamQuestionsPut(BaseModel):
    question_ids: list[UUID] = Field(default_factory=list)


class PracticeStartIn(BaseModel):
    tags: list[str] = Field(default_factory=list)
    limit: int = 10
