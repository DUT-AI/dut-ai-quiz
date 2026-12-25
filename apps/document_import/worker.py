import argparse
import asyncio
import json
import os
from datetime import timedelta

from arq import create_pool
from arq.connections import RedisSettings
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.types import TextContent

from .schema import Extraction

QUEUE = "arq:document_extract"
REDIS = RedisSettings.from_dsn(os.getenv("REDIS_URL", "redis://localhost:6379/0"))


async def extract_document(ctx: dict, filename: str) -> dict:
    async with streamable_http_client(os.environ["QUIZ_MCP_URL"]) as (read, write, _):
        async with ClientSession(
            read, write, read_timeout_seconds=timedelta(seconds=150)
        ) as session:
            await session.initialize()
            result = await session.call_tool(
                "extract_questions", {"filename": filename}
            )
    if result.isError:
        message = " ".join(
            item.text for item in result.content if isinstance(item, TextContent)
        )
        raise RuntimeError(message or "MCP extraction failed")
    return Extraction.model_validate(result.structuredContent).model_dump()


class WorkerSettings:
    functions = [extract_document]
    redis_settings = REDIS
    queue_name = QUEUE
    max_jobs = 2
    poll_delay = 0.1
    job_timeout = 180
    keep_result = 300
    log_results = False


async def submit(filename: str) -> dict:
    redis = await create_pool(REDIS, default_queue_name=QUEUE)
    try:
        job = await redis.enqueue_job("extract_document", filename)
        if job is None:
            raise RuntimeError("Could not enqueue the extraction job")
        return await job.result(timeout=240, poll_delay=0.1)
    finally:
        await redis.aclose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Extract a quiz document via the ARQ worker"
    )
    parser.add_argument("filename", help="Filename in the mounted input directory")
    result = asyncio.run(submit(parser.parse_args().filename))
    print(json.dumps(result, ensure_ascii=False, indent=2))
