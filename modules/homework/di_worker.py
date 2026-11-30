from datetime import timedelta
from typing import Any

import httpx

from core.config import homework_settings, queue_settings
from core.storage import MinioClient
from modules.homework.application.use_cases.evaluate_submission import (
    EvaluateHomeworkSubmissionUseCase,
)
from modules.homework.application.use_cases.register_homework import (
    RegisterHomeworkUseCase,
)
from modules.homework.application.use_cases.retry_stale_homework import (
    RetryStaleHomeworkUseCase,
)
from modules.homework.domain.retry import GradingRetryPolicy
from modules.homework.infrastructure.adapters.archive_reader import (
    S3HomeworkArtifactReader,
)
from modules.homework.infrastructure.adapters.arq_homework_queue import (
    ArqHomeworkGradingQueue,
)
from modules.homework.infrastructure.adapters.gemini_grading_engine import (
    HomeworkGradingEngine,
)
from modules.homework.infrastructure.adapters.llm_clients import (
    GeminiLLMClient,
    OpenAILLMClient,
)
from modules.homework.infrastructure.adapters.manage_notifier import (
    ManageHomeworkSubmissionNotifier,
)
from modules.homework.infrastructure.repositories.postgres_grading_repository import (
    PostgresHomeworkGradingRepository,
)


def build_homework_worker_services(
    http_client: httpx.AsyncClient,
    arq_redis: Any,
) -> tuple[
    RegisterHomeworkUseCase,
    EvaluateHomeworkSubmissionUseCase,
    RetryStaleHomeworkUseCase,
]:
    """Assemble homework grading worker use cases without loading FastAPI or API DI."""
    retry_policy = GradingRetryPolicy(
        max_attempts=homework_settings.homework_grading_max_attempts,
        lease_duration=timedelta(
            seconds=homework_settings.homework_grading_timeout_seconds + 60
        ),
    )
    repository = PostgresHomeworkGradingRepository(retry_policy)
    artifact_reader = S3HomeworkArtifactReader(http_client, MinioClient())
    if homework_settings.homework_llm_provider == "gemini":
        llm_client = GeminiLLMClient(model=homework_settings.homework_grading_model)
    else:
        llm_client = OpenAILLMClient(http_client=http_client)
    grading_engine = HomeworkGradingEngine(llm_client=llm_client)

    register_use_case = RegisterHomeworkUseCase(
        repository,
        artifact_reader,
        grading_engine,
        retry_policy,
    )
    notifier = ManageHomeworkSubmissionNotifier()
    evaluate_use_case = EvaluateHomeworkSubmissionUseCase(
        repository,
        artifact_reader,
        grading_engine,
        register_use_case,
        homework_settings.homework_plagiarism_threshold,
        retry_policy,
        notifier=notifier,
    )
    retry_stale_use_case = RetryStaleHomeworkUseCase(
        repository=repository,
        queue=ArqHomeworkGradingQueue(arq_redis, queue_settings.homework_queue_name),
        stale_homework_minutes=10,
        stale_submission_minutes=15,
        days_limit=7,
        homework_batch_limit=10,
        submission_batch_limit=20,
    )
    return register_use_case, evaluate_use_case, retry_stale_use_case
