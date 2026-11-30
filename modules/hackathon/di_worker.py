import os
from typing import Any

from core.config import sandbox_settings
from modules.hackathon.application.use_cases.evaluate_submission import (
    EvaluateSubmissionUseCase,
)
from modules.hackathon.infrastructure.adapters.csv_evaluator import CsvEvaluator
from modules.hackathon.infrastructure.adapters.minio_artifact_store import (
    MinioArtifactStore,
)
from modules.hackathon.infrastructure.adapters.redis_cancellation import (
    RedisCancellationToken,
)
from modules.hackathon.infrastructure.adapters.redis_event_publisher import (
    RedisSubmissionEventPublisher,
)
from modules.hackathon.infrastructure.repositories.postgres_submission_repository import (
    PostgresSubmissionRepository,
)


def build_hackathon_worker_use_case(redis: Any) -> EvaluateSubmissionUseCase:
    """Lazily assemble the hackathon worker sandbox use case without pulling docker into API."""
    from modules.hackathon.infrastructure.adapters.docker_sandbox import DockerSandbox

    sandbox = DockerSandbox(
        image_name=sandbox_settings.sandbox_image_name,
        log_tail_lines=sandbox_settings.log_max_lines,
    )
    evaluator = CsvEvaluator()
    artifact_store = MinioArtifactStore()
    submission_repo = PostgresSubmissionRepository()
    cancellation = RedisCancellationToken(redis)
    event_publisher = RedisSubmissionEventPublisher(redis)

    return EvaluateSubmissionUseCase(
        sandbox=sandbox,
        evaluator=evaluator,
        artifact_store=artifact_store,
        submission_repo=submission_repo,
        cancellation=cancellation,
        event_publisher=event_publisher,
        sandbox_timeout_seconds=sandbox_settings.sandbox_timeout_seconds,
        sandbox_mem_limit=sandbox_settings.sandbox_mem_limit,
        sandbox_cpu_limit=sandbox_settings.sandbox_cpu_limit,
        log_max_lines=sandbox_settings.log_max_lines,
        sandbox_workspace_root=os.getenv("WORKER_SANDBOX_ROOT"),
    )
