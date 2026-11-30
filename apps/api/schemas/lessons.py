from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from apps.api.schemas.questions import QuestionOut
from modules.learning.application.dtos import (
    LessonEssayQuestionCreateDTO,
    LessonVideoCreateDTO,
)


class LessonOut(BaseModel):
    """Schema for lesson output data."""

    id: UUID
    name: str
    description: str
    order: int
    slug: str | None
    created_at: datetime
    module_id: UUID | None = None
    content_md: str | None = None

    model_config = {"from_attributes": True}


class LessonDetailOut(LessonOut):
    """Schema for detailed lesson output including questions."""

    questions: list[QuestionOut] = []
    has_game_questions: bool = False
    videos: list["LessonVideoOut"] = []
    essay_questions: list["LessonEssayQuestionOut"] = []


class LessonEssayQuestionOut(BaseModel):
    """Schema for essay reflection question output data."""

    id: UUID
    lesson_id: UUID
    question_md: str
    answer_md: str
    order: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LessonEssayQuestionBatchSync(BaseModel):
    """Schema for atomically syncing all essay questions of a lesson."""

    essay_questions: list[LessonEssayQuestionCreateDTO] = []


class LessonVideoUpdate(BaseModel):
    title: str | None = None
    url: str | None = None
    description: str | None = None
    order: int | None = None


class LessonVideoOut(BaseModel):
    id: UUID
    lesson_id: UUID
    title: str
    url: str
    youtube_video_id: str
    start_seconds: int
    order: int
    description: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LessonVideoBatchSync(BaseModel):
    videos: list[LessonVideoCreateDTO] = []


class RelatedLessonOut(BaseModel):
    id: UUID
    name: str
    description: str
    slug: str | None
    score: float
    matched_chunk: str


class RelativeDocumentOut(BaseModel):
    document_title: str
    full_md: str
    relative_chunk: list[str]


class LessonIndexOut(BaseModel):
    lesson_id: UUID
    status: str


class LessonBulkIndexOut(BaseModel):
    total_lessons: int
    queued_lessons: int
    status: str


class LessonMetadataOut(BaseModel):
    slug: str
    name: str
    has_coding: bool
    has_game: bool
    coding_count: int
    game_question_count: int
    is_ready: bool
