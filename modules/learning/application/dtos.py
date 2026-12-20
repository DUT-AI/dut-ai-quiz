from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class LessonDeleteAction(StrEnum):
    REASSIGN = "reassign"
    UNASSIGN = "unassign"
    DELETE = "delete"


class LessonCreateDTO(BaseModel):
    name: str
    description: str = ""
    content_md: str | None = None
    order: int = 0
    slug: str | None = None
    module_id: UUID | None = None


class LessonUpdateDTO(BaseModel):
    name: str | None = None
    description: str | None = None
    content_md: str | None = None
    order: int | None = None
    slug: str | None = None
    module_id: UUID | None = None


class LessonEssayQuestionCreateDTO(BaseModel):
    id: UUID | None = None
    question_md: str
    answer_md: str
    order: int = Field(default=0, ge=0)

    @field_validator("question_md", "answer_md")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Markdown content must not be empty or whitespace-only")
        return value.strip()


class LessonVideoCreateDTO(BaseModel):
    title: str
    url: str
    description: str = ""
    order: int = 0


class LessonReorderItemDTO(BaseModel):
    id: UUID
    order: int
    module_id: UUID | None = None


class LessonReorderDTO(BaseModel):
    items: list[LessonReorderItemDTO]


class ModuleCreateDTO(BaseModel):
    name: str
    description: str = ""
    order: int = 0


class ModuleUpdateDTO(BaseModel):
    name: str | None = None
    description: str | None = None
    order: int | None = None


class ModuleReorderDTO(BaseModel):
    module_ids: list[UUID]


class LessonMetadataOutDTO(BaseModel):
    slug: str
    name: str
    has_coding: bool
    has_game: bool
    coding_count: int
    game_question_count: int
    is_ready: bool


class ExternalLessonSummaryDTO(BaseModel):
    slug: str
    name: str
    has_coding: bool
    coding_count: int
    has_game: bool
    game_question_count: int
    url: str


class ExternalLessonListOutDTO(BaseModel):
    items: list[ExternalLessonSummaryDTO]
    total: int
    page: int
    page_size: int


class ExerciseItemDTO(BaseModel):
    id: UUID
    lesson_id: UUID | None
    title: str
    order_index: int = 0
    is_active: bool = True
    description: str
    created_at: datetime
    has_attachment: bool
    attachment_filename: str | None = None


class LessonExercisesMetadataOutDTO(BaseModel):
    lesson_slug: str
    lesson_name: str
    total_exercises: int
    exercises: list[ExerciseItemDTO]
