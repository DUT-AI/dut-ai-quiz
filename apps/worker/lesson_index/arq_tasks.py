from urllib.parse import urlparse
from uuid import UUID

import httpx
from arq import Retry
from arq.connections import RedisSettings
from loguru import logger
from sqlalchemy import func, select

from core.ai import create_embedding_service
from core.config import ai_settings, queue_settings, redis_settings
from core.database import AsyncSessionLocal
from modules.learning.application.services import (
    LessonChunker,
    LessonEmbeddingIndexer,
)
from modules.learning.domain.entities import lesson_source_hash
from modules.learning.infrastructure.repositories import (
    LessonChunkRepository,
    LessonRepository,
)
from modules.models import register_all_models

register_all_models()


async def startup(ctx):
    logger.info("Starting lesson indexing worker...")
    http_client = httpx.AsyncClient()
    ctx["http_client"] = http_client
    ctx["embedding_service"] = create_embedding_service(http_client)
    ctx["lesson_chunker"] = LessonChunker(
        target_tokens=ai_settings.lesson_chunk_target_tokens,
        max_tokens=ai_settings.lesson_chunk_max_tokens,
    )


async def shutdown(ctx):
    http_client = ctx.get("http_client")
    if http_client:
        await http_client.aclose()
    logger.info("Lesson indexing worker stopped")


async def index_lesson_job(ctx, lesson_id: str, expected_source_hash: str):
    lesson_uuid = UUID(lesson_id)
    async with AsyncSessionLocal() as session:
        await session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(str(lesson_uuid))))
        )
        lesson_repo = LessonRepository(session)
        lesson = await lesson_repo.get(lesson_uuid)
        if lesson is None:
            raise Retry(defer=2)

        current_hash = lesson_source_hash(
            lesson.name, lesson.description, lesson.content_md or ""
        )
        if current_hash != expected_source_hash:
            if ctx.get("job_try", 1) < 3:
                raise Retry(defer=2)
            logger.info(
                "Skipping stale lesson index job {} (current source is {})",
                expected_source_hash,
                current_hash,
            )
            return 0

        indexer = LessonEmbeddingIndexer(
            LessonChunkRepository(session),
            ctx["embedding_service"],
            ctx["lesson_chunker"],
        )
        count = await indexer.index(lesson)
        await session.commit()
        logger.info("Indexed {} chunks for lesson {}", count, lesson_uuid)
        return count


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
    functions = [index_lesson_job]
    redis_settings = _redis_settings_from_config()
    queue_name = queue_settings.lesson_index_queue_name
    on_startup = startup
    on_shutdown = shutdown
