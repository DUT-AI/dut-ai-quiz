from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from app.domain.entities.question import QuestionEntity, QuestionStatus
from app.domain.value_objects import Difficulty, PoolType


@dataclass(frozen=True, slots=True)
class QuestionSimilarityMatch:
    question: QuestionEntity
    score: float


class IQuestionRepository(Protocol):
    """Interface protocol for QuestionRepository database operations."""

    async def get(self, question_id: UUID) -> QuestionEntity | None:
        """Get a single question entity by its UUID."""
        ...

    async def get_by_ids(self, question_ids: list[UUID]) -> list[QuestionEntity]:
        """Fetch multiple question entities in a single query by their UUIDs."""
        ...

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
    ) -> list[QuestionEntity]:
        """List questions matching the filters with pagination."""
        ...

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
    ) -> int:
        """Count questions matching the filters."""
        ...

    async def add(self, entity: QuestionEntity) -> QuestionEntity:
        """Add a new question entity to the store."""
        ...

    async def add_bulk(self, entities: list[QuestionEntity]) -> list[QuestionEntity]:
        """Add a list of question entities to the store in bulk."""
        ...

    async def update(self, entity: QuestionEntity) -> QuestionEntity:
        """Update an existing question entity in the store."""
        ...

    async def delete(self, entity: QuestionEntity) -> None:
        """Delete a question entity from the store."""
        ...

    async def delete_bulk(self, question_ids: list[UUID]) -> int:
        """Delete multiple questions by their IDs and return count deleted."""
        ...

    async def search_similar(
        self,
        *,
        embedding: list[float],
        embedding_model: str,
        pool_type: PoolType | None = None,
        candidate_limit: int = 50,
    ) -> list[QuestionSimilarityMatch]:
        """Return public questions ordered by cosine similarity."""
        ...

    async def count_by_lesson_and_pool(
        self,
        lesson_id: UUID,
        pool_type: PoolType | None = None,
    ) -> int:
        """Count questions assigned to a lesson, optionally filtered by pool_type."""
        ...

    async def reassign_lesson(
        self,
        source_lesson_id: UUID,
        target_lesson_id: UUID | None,
    ) -> int:
        """Reassign all questions from source lesson to target lesson (or None to unassign). Returns count updated."""
        ...

    async def check_questions_in_exams(self, question_ids: list[UUID]) -> bool:
        """Check if any of the given question IDs are linked to exam questions."""
        ...
