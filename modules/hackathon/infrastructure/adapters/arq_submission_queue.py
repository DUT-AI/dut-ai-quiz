from uuid import UUID

from arq.connections import ArqRedis
from redis.asyncio import Redis

from core.config import queue_settings
from modules.hackathon.domain.interfaces import ISubmissionQueue


class ArqSubmissionQueue(ISubmissionQueue):
    """Concrete implementation of ISubmissionQueue using arq (Redis queue)."""

    def __init__(self, redis: Redis) -> None:
        self._arq_redis = ArqRedis(connection_pool=redis.connection_pool)

    async def enqueue_evaluation(
        self,
        submission_id: UUID,
    ) -> None:
        """Enqueues the evaluate submission job reusing the injected Redis connection pool."""
        await self._arq_redis.enqueue_job(
            "evaluate_submission_job",
            submission_id=str(submission_id),
            _job_id=f"submission:{submission_id}",
            _queue_name=queue_settings.hackathon_queue_name,
        )
