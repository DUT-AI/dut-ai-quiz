from datetime import timedelta
from typing import ClassVar
from urllib.parse import urlparse
from uuid import UUID

import httpx
from app.config import settings
from app.infrastructure.clients.minio_client import MinioClient
from arq import Retry, cron
from arq.connections import RedisSettings
from loguru import logger

from worker_evaluate_homework.application.retry import RetryGradingRequested
from worker_evaluate_homework.application.use_cases import (
    EvaluateHomeworkSubmissionUseCase,
    RegisterHomeworkUseCase,
    RetryStaleHomeworkUseCase,
)
from worker_evaluate_homework.domain import InvalidArtifactError
from worker_evaluate_homework.domain.retry import GradingRetryPolicy
from worker_evaluate_homework.infrastructure import (
    GeminiLLMClient,
    HomeworkGradingEngine,
    ManageHomeworkSubmissionNotifier,
    OpenAILLMClient,
    PostgresHomeworkGradingRepository,
    S3HomeworkArtifactReader,
)
from worker_evaluate_homework.infrastructure.arq_queue import ArqHomeworkGradingQueue


async def startup(ctx):
    logger.info("Starting homework evaluation worker...")
    http_client = httpx.AsyncClient()
    retry_policy = GradingRetryPolicy(
        max_attempts=settings.homework_grading_max_attempts,
        lease_duration=timedelta(
            seconds=settings.homework_grading_timeout_seconds + 60
        ),
    )
    repository = PostgresHomeworkGradingRepository(retry_policy)
    artifact_reader = S3HomeworkArtifactReader(
        http_client,
        MinioClient(),
    )
    if settings.homework_llm_provider == "gemini":
        llm_client = GeminiLLMClient(model=settings.homework_grading_model)
    else:
        llm_client = OpenAILLMClient(http_client=http_client)
    grading_engine = HomeworkGradingEngine(llm_client=llm_client)
    register_use_case = RegisterHomeworkUseCase(
        repository,
        artifact_reader,
        grading_engine,
        retry_policy,
    )
    ctx["http_client"] = http_client
    ctx["register_use_case"] = register_use_case
    notifier = ManageHomeworkSubmissionNotifier()
    ctx["evaluate_use_case"] = EvaluateHomeworkSubmissionUseCase(
        repository,
        artifact_reader,
        grading_engine,
        register_use_case,
        settings.homework_plagiarism_threshold,
        retry_policy,
        notifier=notifier,
    )
    ctx["retry_stale_use_case"] = RetryStaleHomeworkUseCase(
        repository=repository,
        queue=ArqHomeworkGradingQueue(ctx["redis"], settings.homework_queue_name),
        stale_homework_minutes=10,
        stale_submission_minutes=15,
        days_limit=7,
        homework_batch_limit=10,
        submission_batch_limit=20,
    )


async def shutdown(ctx):
    http_client = ctx.get("http_client")
    if http_client:
        await http_client.aclose()
    logger.info("Homework evaluation worker stopped")


async def register_homework_job(ctx, homework_id: str):
    use_case: RegisterHomeworkUseCase = ctx["register_use_case"]
    try:
        await use_case.execute(UUID(homework_id))
    except InvalidArtifactError as exc:
        logger.warning("Homework registration {} rejected: {}", homework_id, exc)
        return
    except RetryGradingRequested as exc:
        raise Retry(defer=exc.delay_seconds) from exc
    except Exception:
        logger.exception("Homework registration {} failed", homework_id)
        raise


async def evaluate_homework_job(ctx, submission_id: str):
    use_case: EvaluateHomeworkSubmissionUseCase = ctx["evaluate_use_case"]
    try:
        return await use_case.execute(UUID(submission_id))
    except InvalidArtifactError as exc:
        logger.warning(f"Homework evaluation {submission_id} rejected: {exc}")
        return
    except RetryGradingRequested as exc:
        raise Retry(defer=exc.delay_seconds) from exc
    except Exception as exc:
        logger.exception(f"Homework evaluation {submission_id} failed: {exc}")
        raise


async def sweep_stale_homework_and_submissions_job(ctx):
    use_case: RetryStaleHomeworkUseCase = ctx["retry_stale_use_case"]
    return await use_case.execute()


def _redis_settings_from_config() -> RedisSettings:
    parsed = urlparse(settings.redis_url)
    return RedisSettings(
        host=parsed.hostname or "127.0.0.1",
        port=parsed.port or 6379,
        database=int(parsed.path.lstrip("/") or 0),
        username=parsed.username,
        password=parsed.password,
        ssl=parsed.scheme in {"rediss", "redis+ssl"},
    )


class WorkerSettings:
    functions: ClassVar[list] = [register_homework_job, evaluate_homework_job]
    cron_jobs: ClassVar[list] = [
        cron(
            sweep_stale_homework_and_submissions_job,
            minute={0, 10, 20, 30, 40, 50},
        )
    ]
    redis_settings = _redis_settings_from_config()
    queue_name = settings.homework_queue_name
    max_tries = settings.homework_grading_max_attempts
    keep_result = 0
    max_jobs = 1
    job_timeout = int(settings.homework_grading_timeout_seconds) + 60
    health_check_interval = 15
    on_startup = startup
    on_shutdown = shutdown
