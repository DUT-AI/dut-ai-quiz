from typing import ClassVar
from urllib.parse import urlparse
from uuid import UUID

import httpx
from arq import Retry, cron
from arq.connections import RedisSettings
from loguru import logger

from core.config import homework_settings, queue_settings, redis_settings
from modules.homework.application.retry import RetryGradingRequested
from modules.homework.application.use_cases import (
    EvaluateHomeworkSubmissionUseCase,
    RegisterHomeworkUseCase,
    RetryStaleHomeworkUseCase,
)
from modules.homework.di_worker import build_homework_worker_services
from modules.homework.domain import InvalidArtifactError
from modules.models import register_all_models

register_all_models()


async def startup(ctx):
    logger.info("Starting homework evaluation worker...")
    http_client = httpx.AsyncClient()
    register_uc, evaluate_uc, retry_stale_uc = build_homework_worker_services(
        http_client=http_client,
        arq_redis=ctx["redis"],
    )
    ctx["http_client"] = http_client
    ctx["register_use_case"] = register_uc
    ctx["evaluate_use_case"] = evaluate_uc
    ctx["retry_stale_use_case"] = retry_stale_uc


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
    parsed = urlparse(redis_settings.redis_url)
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
    queue_name = queue_settings.homework_queue_name
    max_tries = homework_settings.homework_grading_max_attempts
    keep_result = 0
    max_jobs = 1
    allow_abort_jobs = True
    job_timeout = int(homework_settings.homework_grading_timeout_seconds) + 60
    health_check_interval = 15
    on_startup = startup
    on_shutdown = shutdown
