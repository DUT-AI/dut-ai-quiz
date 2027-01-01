from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from modules.question_bank.domain.entities import (
    Difficulty,
    PoolType,
    QuestionEntity,
    QuestionStatus,
    TagEntity,
)


@dataclass(frozen=True, slots=True)
class QuestionSimilarityMatch:
    question: QuestionEntity
    score: float


class IQuestionRepository(Protocol):
    async def add_drafts(self, entities: list[QuestionEntity]) -> None: ...

    async def get(
        self, question_id: UUID, *, for_update: bool = False
    ) -> QuestionEntity | None: ...

    async def get_by_ids(self, question_ids: list[UUID]) -> list[QuestionEntity]: ...

    async def list_all(
        self,
        *,
        pool_type: PoolType | None = None,
        difficulty: Difficulty | None = None,
        lesson_id: UUID | None = None,
        import_session_id: UUID | None = None,
        tag: str | None = None,
        status: QuestionStatus | None = None,
        related_questions: bool | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> list[QuestionEntity]: ...

    async def count(
        self,
        *,
        pool_type: PoolType | None = None,
        difficulty: Difficulty | None = None,
        lesson_id: UUID | None = None,
        import_session_id: UUID | None = None,
        tag: str | None = None,
        status: QuestionStatus | None = None,
        related_questions: bool | None = None,
        search: str | None = None,
    ) -> int: ...

    async def add(self, entity: QuestionEntity) -> QuestionEntity: ...

    async def add_bulk(
        self, entities: list[QuestionEntity]
    ) -> list[QuestionEntity]: ...

    async def update(self, entity: QuestionEntity) -> QuestionEntity: ...

    async def delete(self, entity: QuestionEntity) -> None: ...

    async def delete_bulk(self, question_ids: list[UUID]) -> int: ...

    async def search_similar(
        self,
        *,
        embedding: list[float],
        embedding_model: str,
        pool_type: PoolType | None = None,
        candidate_limit: int = 50,
    ) -> list[QuestionSimilarityMatch]: ...

    async def count_by_lesson_and_pool(
        self,
        lesson_id: UUID,
        pool_type: PoolType | None = None,
    ) -> int: ...

    async def count_by_lessons_and_pool(
        self,
        lesson_ids: list[UUID],
        pool_type: PoolType | None = None,
    ) -> dict[UUID, int]: ...

    async def reassign_lesson(
        self,
        source_lesson_id: UUID,
        target_lesson_id: UUID | None,
    ) -> int: ...

    async def check_questions_in_exams(self, question_ids: list[UUID]) -> bool: ...


class ITagRepository(Protocol):
    async def get(self, tag_id: UUID) -> TagEntity | None: ...

    async def get_by_name(self, name: str) -> TagEntity | None: ...

    async def list_all(self) -> list[TagEntity]: ...

    async def add(self, entity: TagEntity) -> TagEntity: ...

    async def delete(self, tag_id: UUID) -> None: ...


class IQuestionAttemptReader(Protocol):
    async def list_completed_ids_by_question_id(
        self, question_id: UUID
    ) -> list[UUID]: ...


class IAttemptRescorer(Protocol):
    async def execute(self, attempt_id: UUID) -> Any: ...
