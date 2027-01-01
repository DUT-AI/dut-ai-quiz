import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from apps.api.di import register_event_handlers, setup_di
from apps.api.exceptions import setup_exception_handlers
from apps.api.quiz_mcp import mcp, mcp_app
from apps.api.routers import (
    attempts,
    auth,
    comments,
    exams,
    external,
    game,
    hackathon_realtime,
    hackathon_registrations,
    hackathon_submissions,
    hackathon_tasks,
    hackathons,
    health,
    homeworks,
    leaderboard,
    lessons,
    me,
    modules,
    pdf_import,
    questions,
    tags,
    uploads,
)
from core.config import app_settings
from modules.models import register_all_models

register_all_models()


def configure_logging() -> None:
    logger.remove()
    logger.add(
        sys.stdout,
        colorize=True,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO",
    )


configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await register_event_handlers(app.state.dishka_container)
    try:
        async with mcp.session_manager.run():
            yield
    finally:
        await app.state.dishka_container.close()


app = FastAPI(title="DUT AI Quiz API", version="0.1.0", lifespan=lifespan)

setup_di(app)
setup_exception_handlers(app)
app.mount("/api/mcp", mcp_app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api/v1")
app.include_router(me.router, prefix="/api/v1")
app.include_router(lessons.router, prefix="/api/v1")
app.include_router(modules.router, prefix="/api/v1")
app.include_router(hackathons.router, prefix="/api/v1")
app.include_router(hackathon_submissions.router, prefix="/api/v1")
app.include_router(hackathon_realtime.router, prefix="/api/v1")
app.include_router(hackathon_tasks.router, prefix="/api/v1")
app.include_router(hackathon_registrations.router, prefix="/api/v1")
app.include_router(questions.router, prefix="/api/v1")
app.include_router(tags.router, prefix="/api/v1")
app.include_router(exams.router, prefix="/api/v1")
app.include_router(attempts.router, prefix="/api/v1")
app.include_router(leaderboard.router, prefix="/api/v1")
app.include_router(game.router, prefix="/api/v1")
app.include_router(uploads.router, prefix="/api/v1")
app.include_router(pdf_import.router, prefix="/api/v1")
app.include_router(external.router, prefix="/api/v1")
app.include_router(comments.router, prefix="/api/v1")
app.include_router(homeworks.router, prefix="/api/v1")
