from abc import ABC, abstractmethod
from typing import Any, Protocol, TypeVar
from uuid import UUID

from pydantic import BaseModel

from modules.homework.domain.entities import (
    HomeworkEntity,
    HomeworkSubmissionEntity,
)
from modules.homework.domain.models import (
    GradeResult,
    HomeworkGradingRecord,
    HomeworkRubric,
    SourceFile,
    StoredFingerprint,
    SubmissionGradingRecord,
)
from modules.homework.domain.retry import GradingAttempt

T = TypeVar("T", bound=BaseModel)


class IHomeworkRepository(ABC):
    @abstractmethod
    async def list_homeworks(
        self,
        lesson_id: UUID | None = None,
    ) -> list[HomeworkEntity]:
        raise NotImplementedError

    @abstractmethod
    async def lesson_exists(self, lesson_id: UUID) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def get_homework(self, homework_id: UUID) -> HomeworkEntity | None:
        raise NotImplementedError

    @abstractmethod
    async def create_homework(self, homework: HomeworkEntity) -> HomeworkEntity:
        raise NotImplementedError

    @abstractmethod
    async def update_homework(self, homework: HomeworkEntity) -> HomeworkEntity:
        raise NotImplementedError

    @abstractmethod
    async def archive_homework(self, homework_id: UUID) -> bool:
        raise NotImplementedError

    @abstractmethod
    async def reset_homework_grading(self, homework_id: UUID) -> HomeworkEntity:
        raise NotImplementedError

    @abstractmethod
    async def pause_homework_grading(
        self,
        homework_id: UUID,
        reason: str = "Đã tạm dừng tạo rubric theo yêu cầu giảng viên",
    ) -> HomeworkEntity:
        raise NotImplementedError

    @abstractmethod
    async def create_submission(
        self, submission: HomeworkSubmissionEntity
    ) -> HomeworkSubmissionEntity:
        raise NotImplementedError

    @abstractmethod
    async def get_submission(
        self, submission_id: UUID
    ) -> HomeworkSubmissionEntity | None:
        raise NotImplementedError

    @abstractmethod
    async def get_latest_submission(
        self, homework_id: UUID, user_id: int
    ) -> HomeworkSubmissionEntity | None:
        raise NotImplementedError

    @abstractmethod
    async def list_my_submissions(
        self, homework_id: UUID, user_id: int
    ) -> list[HomeworkSubmissionEntity]:
        raise NotImplementedError

    @abstractmethod
    async def retry_failed_submission(
        self,
        submission_id: UUID,
        allow_any_non_grading: bool = False,
    ) -> HomeworkSubmissionEntity | None:
        """Atomically move a failed submission (or any non-grading submission if allowed) back to grading."""
        raise NotImplementedError

    @abstractmethod
    async def list_submissions(
        self, homework_id: UUID
    ) -> list[HomeworkSubmissionEntity]:
        raise NotImplementedError

    @abstractmethod
    async def list_completed_user_ids(self, homework_id: UUID) -> list[int]:
        """List users whose latest submission has finished grading."""
        raise NotImplementedError

    @abstractmethod
    async def list_completed_members_by_lesson(self, lesson_id: UUID) -> list[Any]:
        """List member completion stats for homeworks in the given lesson."""
        raise NotImplementedError

    @abstractmethod
    async def count_submitters(self, homework_id: UUID) -> int:
        raise NotImplementedError

    @abstractmethod
    async def count_active_by_lesson(self, lesson_id: UUID) -> int:
        """Count active (non-archived) homeworks assigned to a lesson."""
        raise NotImplementedError

    @abstractmethod
    async def count_active_by_lessons(self, lesson_ids: list[UUID]) -> dict[UUID, int]:
        """Count active (non-archived) homeworks grouped by lesson_id."""
        raise NotImplementedError

    @abstractmethod
    async def list_submissions_for_sync_by_lesson(self, lesson_id: UUID) -> list[Any]:
        """List all submissions in the given lesson for synchronization."""
        raise NotImplementedError


class IHomeworkEvaluationQueue(ABC):
    @abstractmethod
    async def enqueue_registration(self, homework_id: UUID) -> None:
        raise NotImplementedError

    @abstractmethod
    async def cancel_registration(self, homework_id: UUID) -> None:
        raise NotImplementedError

    @abstractmethod
    async def enqueue_evaluation(self, submission_id: UUID) -> None:
        raise NotImplementedError


class IHomeworkSubmissionNotifier(Protocol):
    async def notify_graded(
        self,
        submission: SubmissionGradingRecord,
        homework: HomeworkGradingRecord,
        result: GradeResult,
    ) -> None: ...

    async def notify_failed(
        self,
        submission: SubmissionGradingRecord,
        homework: HomeworkGradingRecord,
        error: str,
    ) -> None: ...


class ILLMClient(Protocol):
    @property
    def input_token_budget(self) -> int: ...

    async def count_tokens(self, prompt: str, system_instruction: str = "") -> int: ...

    async def generate_structured(
        self,
        prompt: str,
        schema: type[T],
        system_instruction: str = "",
    ) -> T: ...


class IHomeworkArtifactReader(Protocol):
    async def read_homework_text(self, object_key: str | None) -> str: ...

    async def read_submission_sources(
        self,
        object_key: str,
    ) -> list[SourceFile]: ...


class IHomeworkGradingEngine(Protocol):
    async def create_rubric(
        self,
        homework: HomeworkGradingRecord,
        attachment_text: str,
    ) -> HomeworkRubric: ...

    async def grade(
        self,
        rubric: HomeworkRubric,
        sources: list[SourceFile],
    ) -> GradeResult: ...


class IHomeworkGradingRepository(Protocol):
    async def get_homework(
        self,
        homework_id: UUID,
    ) -> HomeworkGradingRecord | None: ...

    async def claim_homework(self, homework_id: UUID) -> GradingAttempt | None: ...

    async def save_homework_rubric(
        self,
        homework_id: UUID,
        rubric: dict[str, Any],
        *,
        attempt: GradingAttempt,
    ) -> bool: ...

    async def save_homework_error(
        self,
        homework_id: UUID,
        error: str,
        *,
        attempt: GradingAttempt,
        retryable: bool = False,
    ) -> bool: ...

    async def get_submission(
        self,
        submission_id: UUID,
    ) -> SubmissionGradingRecord | None: ...

    async def claim_submission(self, submission_id: UUID) -> GradingAttempt | None: ...

    async def save_submission_result(
        self,
        submission_id: UUID,
        result: GradeResult,
        plagiarism: list[dict[str, Any]],
        copied_user_id: int | None,
        *,
        attempt: GradingAttempt,
        fingerprints: list[dict[str, Any]],
    ) -> bool: ...

    async def save_submission_error(
        self,
        submission_id: UUID,
        error: str,
        *,
        attempt: GradingAttempt,
        final: bool,
        retryable: bool = False,
    ) -> bool: ...

    async def list_previous_fingerprints(
        self,
        homework_id: UUID,
        user_id: int,
        file_names: list[str],
    ) -> list[StoredFingerprint]: ...

    async def list_stale_homework_ids(
        self,
        stale_minutes: int = 10,
        days_limit: int = 7,
        limit: int = 10,
    ) -> list[UUID]: ...

    async def list_stale_submission_ids(
        self,
        stale_minutes: int = 15,
        days_limit: int = 7,
        limit: int = 20,
    ) -> list[UUID]: ...


class IHomeworkGradingQueue(Protocol):
    """Return False when an equivalent job is already queued."""

    async def enqueue_registration(self, homework_id: UUID) -> bool: ...

    async def enqueue_evaluation(self, submission_id: UUID) -> bool: ...
