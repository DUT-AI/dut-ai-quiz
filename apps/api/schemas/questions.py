from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from modules.question_bank.domain.entities import (
    Difficulty,
    DuplicateStatus,
    PoolType,
    QuestionStatus,
)


class QuestionOptionOut(BaseModel):
    id: str
    text: str
    is_correct: bool | None = None
    fixed: bool

    model_config = {"from_attributes": True}


class QuestionOptionToStudent(BaseModel):
    id: str
    text: str
    is_correct: bool | None = None
    fixed: bool = False

    model_config = {"from_attributes": True}

    @field_validator("is_correct", mode="before")
    @classmethod
    def hide_correctness(cls, v: Any) -> None:
        return None


class QuestionToStudent(BaseModel):
    id: UUID
    pool_type: PoolType
    difficulty: Difficulty
    content: str
    options: list[QuestionOptionToStudent]
    solution: str | None = None
    lesson_id: UUID | None = None
    tags: list[str] = Field(default_factory=list)
    created_by: int
    created_at: datetime
    status: QuestionStatus = QuestionStatus.PUBLIC
    duplicate_status: DuplicateStatus = DuplicateStatus.NONE
    duplicate_of_question_id: UUID | None = None
    is_difficulty_ai_suggested: bool = False
    is_answer_ai_generated: bool = False
    is_solution_ai_generated: bool = False
    import_session_id: UUID | None = None

    model_config = {"from_attributes": True}

    @field_validator("tags", mode="before")
    @classmethod
    def convert_tags_to_str(cls, v: list | None) -> list[str]:
        if not v:
            return []
        return [str(item) for item in v]

    @field_validator("solution", mode="before")
    @classmethod
    def hide_solution(cls, v: Any) -> None:
        return None


class QuestionOut(BaseModel):
    id: UUID
    pool_type: PoolType
    difficulty: Difficulty
    content: str
    options: list[QuestionOptionOut]
    solution: str | None = None
    lesson_id: UUID | None
    tags: list[str]
    created_by: int
    created_at: datetime
    status: QuestionStatus = QuestionStatus.PUBLIC
    duplicate_status: DuplicateStatus = DuplicateStatus.NONE
    duplicate_of_question_id: UUID | None = None
    is_difficulty_ai_suggested: bool = False
    is_answer_ai_generated: bool = False
    is_solution_ai_generated: bool = False
    import_session_id: UUID | None = None

    model_config = {"from_attributes": True}

    @field_validator("tags", mode="before")
    @classmethod
    def convert_tags_to_str(cls, v: list | None) -> list[str]:
        if not v:
            return []
        return [str(item) for item in v]


class PaginatedQuestionsOut(BaseModel):
    items: list[QuestionOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class QuestionBulkDeleteIn(BaseModel):
    question_ids: list[UUID]


class QuestionBulkDeleteOut(BaseModel):
    deleted_count: int


class QuestionAnswerIn(BaseModel):
    option_id: str


class QuestionAnswerOut(BaseModel):
    is_correct: bool
    correct_option_id: str
    solution: str | None = None


class RelatedQuestionsIn(BaseModel):
    content: str = Field(min_length=3, max_length=20_000)
    limit: int = Field(default=10, ge=1, le=50)
    min_score: float | None = Field(default=None, ge=-1, le=1)
    pool_type: PoolType | None = None

    @field_validator("content")
    @classmethod
    def normalize_content(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError(
                "content must contain at least 3 non-whitespace characters"
            )
        return value


class RelatedQuestionOptionOut(BaseModel):
    id: str
    text: str
    fixed: bool


class RelatedQuestionOut(BaseModel):
    id: UUID
    content: str
    pool_type: PoolType
    difficulty: Difficulty
    options: list[RelatedQuestionOptionOut]
    lesson_id: UUID | None
    tags: list[str]
    score: float
