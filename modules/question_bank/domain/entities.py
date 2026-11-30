import dataclasses
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


class PoolType(StrEnum):
    PRACTICE = "PRACTICE"
    EXAM = "EXAM"
    GAME = "GAME"


class Difficulty(StrEnum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"


class QuestionStatus(StrEnum):
    DRAFT = "DRAFT"
    PUBLIC = "PUBLIC"


class DuplicateStatus(StrEnum):
    UNIQUE = "UNIQUE"
    NONE = "NONE"
    POSSIBLE_DUPLICATE = "POSSIBLE_DUPLICATE"
    EXACT_DUPLICATE = "EXACT_DUPLICATE"


@dataclasses.dataclass
class QuestionOptionEntity:
    id: str
    text: str
    is_correct: bool | None
    fixed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "text": self.text,
            "is_correct": self.is_correct,
            "fixed": self.fixed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "QuestionOptionEntity":
        raw_text = data["text"] if "text" in data else data.get("content", "")
        return cls(
            id=str(data["id"]),
            text=str(raw_text) if raw_text is not None else "",
            is_correct=data.get("is_correct"),
            fixed=bool(data.get("fixed", False)),
        )


@dataclasses.dataclass
class QuestionEntity:
    id: UUID
    pool_type: PoolType
    difficulty: Difficulty
    content: str
    options: list[QuestionOptionEntity]
    solution: str | None
    lesson_id: UUID | None
    tags: list[UUID] | list[str]
    created_by: int
    created_at: datetime
    embedding: list[float] | None = None
    embedding_model: str | None = None
    embedding_source_hash: str | None = None
    status: QuestionStatus = QuestionStatus.PUBLIC
    duplicate_status: DuplicateStatus = DuplicateStatus.NONE
    duplicate_of_question_id: UUID | None = None
    is_difficulty_ai_suggested: bool = False
    is_answer_ai_generated: bool = False
    is_solution_ai_generated: bool = False
    import_session_id: UUID | None = None
    review_locked_by: int | None = None
    review_locked_at: datetime | None = None


@dataclasses.dataclass
class TagEntity:
    """Domain entity representing a tag."""

    id: UUID
    name: str
    created_at: datetime
