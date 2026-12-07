from urllib.parse import urlparse
from uuid import UUID

import httpx
from arq.connections import RedisSettings
from loguru import logger
from redis.asyncio import from_url

from core.config import redis_settings
from core.database import AsyncSessionLocal
from modules.models import register_all_models
from modules.pdf_import.di_worker import build_process_pdf_import_use_case

register_all_models()


async def startup(ctx):
    logger.info("Starting up PDF worker entrypoint...")
    redis = from_url(redis_settings.redis_url, decode_responses=True)
    rs = _redis_settings_from_config()
    logger.info(
        "Worker queue target: Redis {}:{} database {}", rs.host, rs.port, rs.database
    )

    ctx["redis"] = redis
    ctx["http_client"] = httpx.AsyncClient()
    logger.info("PDF Worker components initialized.")


async def shutdown(ctx):
    logger.info("Shutting down PDF worker entrypoint...")
    redis = ctx.get("redis")
    if redis:
        await redis.aclose()
    http_client = ctx.get("http_client")
    if http_client:
        await http_client.aclose()


async def parse_pdf_job(
    ctx,
    job_id: str,
    file_path: str,
    user_id: int,
    lesson_id: str | None,
    target_scope: str | None,
    password: str | None,
):
    logger.info(f"Received PDF import job: {job_id}")
    async with AsyncSessionLocal() as session:
        use_case = build_process_pdf_import_use_case(session)
        try:
            await use_case.execute(
                job_id=UUID(job_id),
                file_path=file_path,
                user_id=user_id,
                lesson_id=lesson_id,
                target_scope=target_scope,
                password=password,
            )
            await session.commit()
            logger.info(f"PDF import job {job_id} completed and committed to DB.")
        except Exception as e:
            await session.rollback()
            logger.error(f"PDF import job {job_id} failed: {e}")
            raise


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
    functions = [parse_pdf_job]
    queue_name = "arq:pdf_queue"
    redis_settings = _redis_settings_from_config()
    on_startup = startup
    on_shutdown = shutdown
