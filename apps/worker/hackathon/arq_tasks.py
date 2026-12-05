from urllib.parse import urlparse

from arq import cron
from arq.connections import RedisSettings
from loguru import logger
from redis.asyncio import from_url

from core.config import (
    queue_settings,
    redis_settings,
    s3_settings,
    sandbox_settings,
)
from modules.hackathon.application.use_cases.evaluate_submission import (
    EvaluateSubmissionUseCase,
)
from modules.hackathon.di_worker import build_hackathon_worker_use_case
from modules.models import register_all_models

register_all_models()


async def startup(ctx):
    logger.info("Starting hackathon worker...")
    redis = from_url(redis_settings.redis_url, decode_responses=True)
    arq_redis_settings = _redis_settings_from_config()
    logger.info(
        "Worker queue target: Redis {}:{} database {}",
        arq_redis_settings.host,
        arq_redis_settings.port,
        arq_redis_settings.database,
    )

    ctx["redis"] = redis
    evaluate_use_case = build_hackathon_worker_use_case(redis)
    ctx["evaluate_use_case"] = evaluate_use_case
    logger.info("Hackathon worker components successfully initialized.")
    recovered = await evaluate_use_case.recover_stale_extracting_submissions(
        stale_seconds=300
    )
    if recovered:
        logger.info("Recovered {} stale extracting submissions on startup.", recovered)


async def shutdown(ctx):
    logger.info("Shutting down hackathon worker...")
    redis = ctx.get("redis")
    if redis:
        await redis.aclose()


async def evaluate_submission_job(
    ctx,
    submission_id: str,
):
    logger.info(f"Received submission job event for ID: {submission_id}")
    use_case: EvaluateSubmissionUseCase = ctx["evaluate_use_case"]

    try:
        score = await use_case.execute(submission_id=submission_id)
        if score is None:
            logger.info(f"Job finished without score for Submission {submission_id}")
        else:
            logger.info(
                f"Job completed successfully. Submission {submission_id} scored: {score}"
            )
        return score
    except Exception as exc:
        logger.error(f"Job failed for Submission {submission_id}: {exc}")
        raise


async def sweep_stale_submissions_job(ctx):
    use_case: EvaluateSubmissionUseCase = ctx["evaluate_use_case"]
    recovered = await use_case.recover_stale_extracting_submissions(stale_seconds=300)
    failed = await use_case.sweep_stale_submissions(
        uploading_timeout_seconds=s3_settings.presigned_url_expire_seconds + 300,
        processing_timeout_seconds=sandbox_settings.sandbox_timeout_seconds + 300,
    )
    return recovered + failed


def _redis_settings_from_config() -> RedisSettings:
    parsed = urlparse(redis_settings.redis_url)
    database = int(parsed.path.lstrip("/") or 0)
    return RedisSettings(
        host=parsed.hostname or "127.0.0.1",
        port=parsed.port or 6379,
        database=database,
        username=parsed.username,
        password=parsed.password,
        ssl=parsed.scheme in {"rediss", "redis+ssl"},
    )


class WorkerSettings:
    functions = [evaluate_submission_job]
    cron_jobs = [
        cron(
            sweep_stale_submissions_job,
            minute={0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55},
        )
    ]
    redis_settings = _redis_settings_from_config()
    queue_name = queue_settings.hackathon_queue_name
    on_startup = startup
    on_shutdown = shutdown
