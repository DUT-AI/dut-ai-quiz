from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from arq.constants import (
    abort_jobs_ss,
    in_progress_key_prefix,
    job_key_prefix,
    retry_key_prefix,
)
from redis.exceptions import RedisError

from apps.worker.evaluate_homework.arq_tasks import WorkerSettings
from modules.homework.domain.exceptions import HomeworkWorkerUnavailableException
from modules.homework.infrastructure.adapters.arq_homework_queue import (
    ArqHomeworkEvaluationQueue,
)


def _queue(redis: AsyncMock, arq_redis: AsyncMock) -> ArqHomeworkEvaluationQueue:
    queue = object.__new__(ArqHomeworkEvaluationQueue)
    queue._redis = redis
    queue._arq_redis = arq_redis
    return queue


@pytest.mark.asyncio
async def test_homework_queue_rejects_redis_without_live_worker() -> None:
    redis = AsyncMock()
    redis.get.return_value = None
    arq_redis = AsyncMock()

    with pytest.raises(HomeworkWorkerUnavailableException):
        await _queue(redis, arq_redis).enqueue_evaluation(uuid4())

    arq_redis.enqueue_job.assert_not_awaited()


@pytest.mark.asyncio
async def test_homework_queue_enqueues_when_worker_is_healthy() -> None:
    redis = AsyncMock()
    redis.get.return_value = "healthy"
    arq_redis = AsyncMock()
    submission_id = uuid4()

    await _queue(redis, arq_redis).enqueue_evaluation(submission_id)

    arq_redis.enqueue_job.assert_awaited_once_with(
        "evaluate_homework_job",
        submission_id=str(submission_id),
        _queue_name="arq:homework",
        _job_id=f"homework-evaluate:{submission_id}",
        _defer_by=1,
    )


@pytest.mark.asyncio
async def test_enqueue_registration_clears_prior_abort_marker() -> None:
    redis = AsyncMock()
    redis.get.return_value = "healthy"
    arq_redis = AsyncMock()
    homework_id = uuid4()
    job_id = f"homework-register:{homework_id}"

    await _queue(redis, arq_redis).enqueue_registration(homework_id)

    redis.zrem.assert_awaited_once_with(abort_jobs_ss, job_id)
    arq_redis.enqueue_job.assert_awaited_once_with(
        "register_homework_job",
        homework_id=str(homework_id),
        _queue_name="arq:homework",
        _job_id=job_id,
        _defer_by=1,
    )


@pytest.mark.asyncio
async def test_cancel_registration_removes_redis_job_keys_and_signals_abort() -> None:
    redis = AsyncMock()
    arq_redis = AsyncMock()
    homework_id = uuid4()
    job_id = f"homework-register:{homework_id}"

    await _queue(redis, arq_redis).cancel_registration(homework_id)

    redis.zrem.assert_awaited_once_with("arq:homework", job_id)
    redis.delete.assert_awaited_once_with(
        f"{job_key_prefix}{job_id}",
        f"{retry_key_prefix}{job_id}",
        f"{in_progress_key_prefix}{job_id}",
    )
    redis.zadd.assert_awaited_once()
    assert WorkerSettings.allow_abort_jobs is True


@pytest.mark.asyncio
async def test_cancel_registration_tolerates_redis_errors() -> None:
    redis = AsyncMock()
    redis.zrem.side_effect = RedisError("redis unavailable")
    arq_redis = AsyncMock()

    await _queue(redis, arq_redis).cancel_registration(uuid4())
