from datetime import datetime
from typing import Protocol
from uuid import UUID

from modules.assessment.domain.entities import (
    AttemptAnswerEntity,
    AttemptEntity,
    ExamEntity,
    FocusEventEntity,
)
from modules.question_bank.domain.entities import QuestionEntity


class IAttemptRepository(Protocol):
    """Interface protocol for AttemptRepository database operations."""

    async def count_for_user_exam(self, user_id: int, exam_id: UUID) -> int:
        """Count total attempts for a user on a specific exam."""
        ...

    async def count_completed_for_user_exam(self, user_id: int, exam_id: UUID) -> int:
        """Count completed attempts for a user on a specific exam."""
        ...

    async def get_active_for_user_exam(
        self, user_id: int, exam_id: UUID
    ) -> AttemptEntity | None:
        """Find an active (IN_PROGRESS) attempt for user and exam."""
        ...

    async def get(self, attempt_id: UUID) -> AttemptEntity | None:
        """Get a single attempt entity by its UUID."""
        ...

    async def add(self, entity: AttemptEntity) -> AttemptEntity:
        """Add a new attempt entity to the store."""
        ...

    async def save(self, entity: AttemptEntity) -> AttemptEntity:
        """Save/update an existing attempt entity in the store."""
        ...

    async def list_answers(self, attempt_id: UUID) -> list[AttemptAnswerEntity]:
        """List all answers recorded for a specific attempt."""
        ...

    async def upsert_answer(
        self, attempt_id: UUID, question_id: UUID, selected_option_id: str | None
    ) -> AttemptAnswerEntity:
        """Insert or update an answer for an attempt question."""
        ...

    async def list_for_exam(
        self, exam_id: UUID, offset: int = 0, limit: int = 100
    ) -> list[AttemptEntity]:
        """List attempts for an exam with pagination."""
        ...

    async def list_all_for_exam(self, exam_id: UUID) -> list[AttemptEntity]:
        """List all attempts for an exam ordered by start time."""
        ...

    async def list_for_user(self, user_id: int) -> list[tuple[AttemptEntity, str]]:
        """List all attempts for a user, paired with the exam title."""
        ...

    async def leaderboard_best_per_user(
        self, exam_id: UUID, limit: int = 100
    ) -> list[tuple[int, float]]:
        """Get the leaderboard of best completed scores per user for an exam."""
        ...

    async def list_completed_ids_by_question_id(self, question_id: UUID) -> list[UUID]:
        """List all completed attempt IDs that answered a specific question ID."""
        ...

    async def list_all_answers_for_exam(
        self, exam_id: UUID
    ) -> list[AttemptAnswerEntity]:
        """List all answers from completed attempts of an exam."""
        ...

    async def list_for_user_and_exam(
        self, exam_id: UUID, user_id: int
    ) -> list[AttemptEntity]:
        """List all attempts for a specific user and exam ordered by start time descending."""
        ...

    async def delete_attempt(self, attempt_id: UUID) -> bool:
        """Cascade delete an attempt along with its answers and focus events."""
        ...


class IAttemptAnswerRepository(Protocol):
    """Interface protocol for AttemptAnswerRepository database operations."""

    async def list_for_attempt(self, attempt_id: UUID) -> list[AttemptAnswerEntity]:
        """List all answers recorded for a specific attempt ID."""
        ...


class IExamRepository(Protocol):
    """Interface protocol for ExamRepository database operations."""

    async def get(self, exam_id: UUID) -> ExamEntity | None:
        """Get a single exam entity by its UUID."""
        ...

    async def list_for_teacher(self, user_id: int) -> list[ExamEntity]:
        """List all exams created by or shared with a teacher."""
        ...

    async def list_published_for_student(
        self, user_id: int, now: datetime
    ) -> list[ExamEntity]:
        """List all published and active exams for a student."""
        ...

    async def add(self, entity: ExamEntity) -> ExamEntity:
        """Add a new exam entity to the store."""
        ...

    async def update(self, entity: ExamEntity) -> ExamEntity:
        """Update an existing exam entity in the store."""
        ...

    async def delete(self, entity: ExamEntity) -> None:
        """Delete an exam entity from the store."""
        ...


class IExamQuestionRepository(Protocol):
    """Interface protocol for ExamQuestionRepository database operations."""

    async def list_question_ids_ordered(self, exam_id: UUID) -> list[UUID]:
        """List question IDs associated with an exam, ordered by position."""
        ...

    async def replace_all(self, exam_id: UUID, question_ids: list[UUID]) -> None:
        """Replace all questions in an exam with the specified list of question IDs."""
        ...

    async def load_questions_ordered(self, exam_id: UUID) -> list[QuestionEntity]:
        """Load full QuestionEntity objects for an exam, ordered by position."""
        ...


class IFocusEventRepository(Protocol):
    """Interface protocol for FocusEventRepository database operations."""

    async def add(self, entity: FocusEventEntity) -> FocusEventEntity:
        """Add a focus event entity to the store."""
        ...

    async def exists_for_client_event(self, client_event_id: str) -> bool:
        """Check if a focus event with the given client_event_id already exists."""
        ...

    async def list_for_attempt(self, attempt_id) -> list[FocusEventEntity]:
        """List all focus events for an attempt ordered by timestamp."""
        ...

    async def delete(self, event_id) -> bool:
        """Delete a single focus event by id. Returns True if deleted."""
        ...

    async def delete_for_attempt(self, attempt_id) -> int:
        """Delete all focus events for an attempt. Returns the number of deleted rows."""
        ...
