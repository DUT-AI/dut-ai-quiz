import time
from uuid import UUID

from arq.connections import ArqRedis
from arq.constants import (
    abort_jobs_ss,
    in_progress_key_prefix,
    job_key_prefix,
    retry_key_prefix,
)
from loguru import logger
from redis.asyncio import Redis
from redis.exceptions import RedisError

from core.config import homework_settings, queue_settings
from modules.homework.domain.exceptions import HomeworkWorkerUnavailableException
from modules.homework.domain.interfaces import IHomeworkEvaluationQueue


class ArqHomeworkEvaluationQueue(IHomeworkEvaluationQueue):
    def __init__(self, redis: Redis) -> None:
        self._redis = redis
        self._arq_redis = ArqRedis(connection_pool=redis.connection_pool)

    async def _ensure_worker_available(self) -> None:
        health_key = f"{queue_settings.homework_queue_name}:health-check"
        try:
            worker_health = await self._redis.get(health_key)
        except RedisError as exc:
            raise HomeworkWorkerUnavailableException() from exc
        if worker_health is None:
            raise HomeworkWorkerUnavailableException()

    async def enqueue_registration(self, homework_id: UUID) -> None:
        if not homework_settings.homework_grading_enabled:
            return
        await self._ensure_worker_available()
        job_id = f"homework-register:{homework_id}"
        try:
            await self._redis.zrem(abort_jobs_ss, job_id)
            await self._arq_redis.enqueue_job(
                "register_homework_job",
                homework_id=str(homework_id),
                _queue_name=queue_settings.homework_queue_name,
                _job_id=job_id,
                _defer_by=1,
            )
        except RedisError as exc:
            raise HomeworkWorkerUnavailableException() from exc

    async def cancel_registration(self, homework_id: UUID) -> None:
        job_id = f"homework-register:{homework_id}"
        try:
            await self._redis.zrem(queue_settings.homework_queue_name, job_id)
            await self._redis.delete(
                f"{job_key_prefix}{job_id}",
                f"{retry_key_prefix}{job_id}",
                f"{in_progress_key_prefix}{job_id}",
            )
            await self._redis.zadd(abort_jobs_ss, {job_id: int(time.time() * 1000)})
        except RedisError as exc:
            logger.warning(
                "Could not cancel Redis registration job for homework {}: {}",
                homework_id,
                exc,
            )

    async def enqueue_evaluation(self, submission_id: UUID) -> None:
        await self._ensure_worker_available()
        try:
            await self._arq_redis.enqueue_job(
                "evaluate_homework_job",
                submission_id=str(submission_id),
                _queue_name=queue_settings.homework_queue_name,
                _job_id=f"homework-evaluate:{submission_id}",
                _defer_by=1,
            )
        except RedisError as exc:
            raise HomeworkWorkerUnavailableException() from exc


class ArqHomeworkGradingQueue:
    def __init__(self, redis: ArqRedis, queue_name: str) -> None:
        self._redis = redis
        self._queue_name = queue_name

    async def enqueue_registration(self, homework_id: UUID) -> bool:
        job = await self._redis.enqueue_job(
            "register_homework_job",
            homework_id=str(homework_id),
            _queue_name=self._queue_name,
            _job_id=f"homework-register:{homework_id}",
            _defer_by=1,
        )
        return job is not None

    async def enqueue_evaluation(self, submission_id: UUID) -> bool:
        job = await self._redis.enqueue_job(
            "evaluate_homework_job",
            submission_id=str(submission_id),
            _queue_name=self._queue_name,
            _job_id=f"homework-evaluate:{submission_id}",
            _defer_by=1,
        )
        return job is not None
