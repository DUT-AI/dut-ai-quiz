from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import datetime
from typing import Any, Protocol
from uuid import UUID

from modules.hackathon.domain.entities import (
    HackathonEntity,
    HackathonRegistrationEntity,
    HackathonSubmissionEntity,
    HackathonTaskEntity,
    HackathonTeamEntity,
)
from modules.hackathon.domain.value_objects import SubmissionStorageInfo

# --- from apps/api/app/domain/interfaces/hackathon_repo.py ---


class IHackathonRepository(Protocol):
    async def get(self, hackathon_id: UUID) -> HackathonEntity | None: ...

    async def list_for_admin(self, user_id: int) -> list[HackathonEntity]: ...

    async def list_all(self) -> list[HackathonEntity]: ...

    async def add(self, entity: HackathonEntity) -> HackathonEntity: ...

    async def update(self, entity: HackathonEntity) -> HackathonEntity: ...

    async def delete(self, entity: HackathonEntity) -> None: ...


class IHackathonTaskRepository(Protocol):
    async def exists_name(self, hackathon_id: UUID, name: str) -> bool: ...

    async def get(self, task_id: UUID) -> HackathonTaskEntity | None: ...

    async def list_for_hackathon(
        self, hackathon_id: UUID
    ) -> list[HackathonTaskEntity]: ...

    async def add(self, entity: HackathonTaskEntity) -> HackathonTaskEntity: ...

    async def update(self, entity: HackathonTaskEntity) -> HackathonTaskEntity: ...

    async def delete(self, entity: HackathonTaskEntity) -> None: ...


class IHackathonTeamRepository(Protocol):
    async def get(self, team_id: UUID) -> HackathonTeamEntity | None: ...

    async def get_by_code(self, code: str) -> HackathonTeamEntity | None: ...

    async def exists_name(self, hackathon_id: UUID, name: str) -> bool: ...

    async def get_user_team(
        self, hackathon_id: UUID, user_id: int
    ) -> HackathonTeamEntity | None: ...

    async def add(self, entity: HackathonTeamEntity) -> HackathonTeamEntity: ...

    async def update(self, entity: HackathonTeamEntity) -> HackathonTeamEntity: ...

    async def delete(self, entity: HackathonTeamEntity) -> None: ...


class IHackathonRegistrationRepository(Protocol):
    async def get(
        self, registration_id: UUID
    ) -> HackathonRegistrationEntity | None: ...

    async def get_user_registration(
        self, hackathon_id: UUID, user_id: int
    ) -> HackathonRegistrationEntity | None: ...

    async def get_team_registration(
        self, hackathon_id: UUID, team_id: UUID
    ) -> HackathonRegistrationEntity | None: ...

    async def list_for_hackathon(
        self, hackathon_id: UUID
    ) -> list[HackathonRegistrationEntity]: ...

    async def add(
        self, entity: HackathonRegistrationEntity
    ) -> HackathonRegistrationEntity: ...

    async def update(
        self, entity: HackathonRegistrationEntity
    ) -> HackathonRegistrationEntity: ...

    async def update_full(
        self, entity: HackathonRegistrationEntity
    ) -> HackathonRegistrationEntity: ...

    async def delete(self, entity: HackathonRegistrationEntity) -> None: ...


class IHackathonSubmissionRepository(Protocol):
    async def get(self, submission_id: UUID) -> HackathonSubmissionEntity | None: ...

    async def add(
        self, entity: HackathonSubmissionEntity
    ) -> HackathonSubmissionEntity: ...

    async def update(
        self, entity: HackathonSubmissionEntity
    ) -> HackathonSubmissionEntity: ...

    async def list_for_task(
        self, task_id: UUID, user_id: int | None = None, team_id: UUID | None = None
    ) -> list[HackathonSubmissionEntity]: ...

    async def count_submissions(
        self, task_id: UUID, user_id: int | None = None, team_id: UUID | None = None
    ) -> int: ...

    async def acquire_quota_lock(
        self, task_id: UUID, user_id: int | None = None, team_id: UUID | None = None
    ) -> None: ...

    async def commit(self) -> None: ...

    async def list_for_hackathon(
        self, hackathon_id: UUID
    ) -> list[HackathonSubmissionEntity]: ...

    async def get_last_submission(
        self, task_id: UUID, user_id: int | None = None, team_id: UUID | None = None
    ) -> HackathonSubmissionEntity | None: ...


# --- from apps/api/app/domain/interfaces/hackathon_event_subscriber.py ---


class IHackathonEventSubscriber(Protocol):
    def subscribe_submission_events(self) -> AsyncIterator[dict | None]:
        """Lắng nghe các sự kiện nộp bài. Yield None khi timeout (để heartbeat)."""
        ...


# --- from apps/api/app/domain/interfaces/hackathon_leaderboard_cache.py ---


class IHackathonLeaderboardCache(Protocol):
    async def get(
        self, hackathon_id: UUID, is_private: bool = False
    ) -> list[dict] | None:
        """Lấy bảng xếp hạng từ cache."""
        ...

    async def set(
        self, hackathon_id: UUID, leaderboard: list[dict], is_private: bool = False
    ) -> None:
        """Lưu bảng xếp hạng vào cache."""
        ...

    async def invalidate(self, hackathon_id: UUID) -> None:
        """Remove public and private cached leaderboards for a hackathon."""
        ...


# --- from apps/api/app/domain/interfaces/hackathon_submission_store.py ---


class IHackathonSubmissionStore(Protocol):
    """Interface protocol for storing hackathon submission files."""

    def upload_submission_files(
        self,
        submission_id: str,
        hackathon_slug: str,
        sender_slug: str,
        script_file: Any,
        model_file: Any | None = None,
        model_filename: str | None = None,
    ) -> SubmissionStorageInfo:
        """Upload script and optional model weights files and return storage details."""
        ...


# --- from apps/api/app/domain/interfaces/submission_queue.py ---


class ISubmissionQueue(Protocol):
    """Interface protocol for enqueueing evaluation jobs in the background queue."""

    async def enqueue_evaluation(
        self,
        submission_id: UUID,
    ) -> None:
        """Enqueue a background job to evaluate a hackathon submission."""
        ...


# --- from apps/worker/worker-hackathon/worker_hackathon/domain/interfaces/artifact_store.py ---


class IArtifactStore(ABC):
    @abstractmethod
    def download_file(self, key_or_url: str, destination_path: str) -> None:
        """Download an artifact reference to a local path."""
        pass

    @abstractmethod
    def upload_file(
        self, source_path: str, key: str, content_type: str | None = None
    ) -> str:
        """Upload a local artifact and return its object URL."""
        pass

    @abstractmethod
    def object_key_from_reference(self, key_or_url: str) -> str:
        """Normalize an S3 key or object URL into a bucket key."""
        pass


# --- from apps/worker/worker-hackathon/worker_hackathon/domain/interfaces/cancellation.py ---


class ICancellationToken(ABC):
    @abstractmethod
    async def is_cancelled(self, submission_id: UUID) -> bool:
        """Return True when a submission has been cancelled by the API."""
        pass


# --- from apps/worker/worker-hackathon/worker_hackathon/domain/interfaces/evaluator.py ---


class IEvaluator(ABC):
    @abstractmethod
    def evaluate(
        self, ground_truth_path: str, prediction_path: str, metric_type: str
    ) -> float:
        """
        Evaluates a prediction file against the ground truth and returns a score.
        """
        pass


# --- from apps/worker/worker-hackathon/worker_hackathon/domain/interfaces/event_publisher.py ---


class ISubmissionEventPublisher(ABC):
    @abstractmethod
    async def publish_submission_update(
        self, submission: HackathonSubmissionEntity, event_type: str
    ) -> None:
        """Publish a submission status update for realtime consumers."""
        pass


# --- from apps/worker/worker-hackathon/worker_hackathon/domain/interfaces/sandbox.py ---

CancelCheck = Callable[[], Awaitable[bool]]


class ISandbox(ABC):
    @abstractmethod
    async def run_script(
        self,
        script_dir: str,
        script_name: str,
        timeout_seconds: int = 30,
        mem_limit: str = "256m",
        nano_cpus: int = 1000000000,
        submission_id: str | None = None,
        cancel_check: CancelCheck | None = None,
    ) -> dict[str, Any]:
        """
        Executes a script inside an isolated environment.
        """
        pass


# --- from apps/worker/worker-hackathon/worker_hackathon/domain/interfaces/submission_repository.py ---


class ISubmissionRepository(ABC):
    @abstractmethod
    async def get_submission(
        self, submission_id: UUID
    ) -> HackathonSubmissionEntity | None:
        """Load a submission by id."""
        pass

    @abstractmethod
    async def get_task(self, task_id: UUID) -> HackathonTaskEntity | None:
        """Load the hackathon task related to a submission."""
        pass

    @abstractmethod
    async def update_submission(
        self, submission: HackathonSubmissionEntity
    ) -> HackathonSubmissionEntity:
        """Persist submission status, score, error and logs."""
        pass

    @abstractmethod
    async def list_stale_active_submissions(
        self,
        uploading_stale_before: datetime,
        processing_stale_before: datetime,
    ) -> list[HackathonSubmissionEntity]:
        """Load active submissions that have exceeded their allowed runtime."""
        pass
