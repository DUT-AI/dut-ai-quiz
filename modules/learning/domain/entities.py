import hashlib
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass
class ModuleEntity:
    """Domain entity representing a learning module."""

    id: UUID
    name: str
    description: str
    order: int
    created_at: datetime


@dataclass
class LessonEntity:
    """Domain entity representing a lesson."""

    id: UUID
    name: str
    description: str
    order: int
    slug: str | None
    created_at: datetime
    module_id: UUID | None = None
    content_md: str | None = None


@dataclass
class LessonVideoEntity:
    """Domain entity representing a YouTube reference video attached to a lesson."""

    id: UUID
    lesson_id: UUID
    title: str
    url: str
    youtube_video_id: str
    start_seconds: int = 0
    order: int = 0
    description: str = ""
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass
class LessonEssayQuestionEntity:
    """Domain entity representing a Markdown essay reflection question attached to a lesson."""

    id: UUID
    lesson_id: UUID
    question_md: str
    answer_md: str
    order: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True)
class LessonChunkEntity:
    id: UUID
    lesson_id: UUID
    chunk_index: int
    content: str
    contextual_content: str
    heading_path: tuple[str, ...]
    token_count: int
    metadata: dict[str, Any]
    source_hash: str
    embedding: list[float]
    embedding_model: str


def lesson_source_hash(name: str, description: str, content_md: str) -> str:
    """Return the source version used to detect stale lesson embeddings."""
    source = f"{name}\n{description}\n{content_md}"
    return hashlib.sha256(source.encode("utf-8")).hexdigest()
