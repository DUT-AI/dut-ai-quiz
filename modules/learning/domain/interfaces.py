from typing import Protocol
from uuid import UUID

from modules.learning.domain.entities import (
    LessonChunkEntity,
    LessonEntity,
    LessonEssayQuestionEntity,
    LessonVideoEntity,
    ModuleEntity,
)
from modules.learning.domain.value_objects import LessonChunkMatch


class IModuleRepository(Protocol):
    async def list_all(
        self,
        *,
        q: str | None = None,
        name: str | None = None,
        description: str | None = None,
        order: int | None = None,
    ) -> list[ModuleEntity]: ...

    async def get(self, module_id: UUID) -> ModuleEntity | None: ...

    async def get_by_name(self, name: str) -> ModuleEntity | None: ...

    async def add(self, entity: ModuleEntity) -> ModuleEntity: ...

    async def update(self, entity: ModuleEntity) -> ModuleEntity: ...

    async def delete(self, entity: ModuleEntity) -> None: ...


class ILessonRepository(Protocol):
    async def list_all(self) -> list[LessonEntity]: ...

    async def search_paginated(
        self,
        *,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[LessonEntity], int]: ...

    async def get(self, lesson_id: UUID) -> LessonEntity | None: ...

    async def get_by_slug(self, slug: str) -> LessonEntity | None: ...

    async def get_by_identifier(self, identifier: str) -> LessonEntity | None: ...

    async def add(self, entity: LessonEntity) -> LessonEntity: ...

    async def update(self, entity: LessonEntity) -> LessonEntity: ...

    async def bulk_update_order(
        self, items: list[tuple[UUID, int, UUID | None]]
    ) -> None: ...

    async def delete(self, entity: LessonEntity) -> None: ...


class ILessonVideoRepository(Protocol):
    async def list_by_lesson_id(self, lesson_id: UUID) -> list[LessonVideoEntity]: ...

    async def get(self, video_id: UUID) -> LessonVideoEntity | None: ...

    async def add(self, entity: LessonVideoEntity) -> LessonVideoEntity: ...

    async def replace_lesson_videos(
        self, lesson_id: UUID, new_videos: list[LessonVideoEntity]
    ) -> list[LessonVideoEntity]: ...

    async def delete(self, video_id: UUID) -> bool: ...


class ILessonEssayQuestionRepository(Protocol):
    async def list_by_lesson_id(
        self, lesson_id: UUID
    ) -> list[LessonEssayQuestionEntity]: ...

    async def replace_lesson_essay_questions(
        self, lesson_id: UUID, items: list[LessonEssayQuestionEntity]
    ) -> list[LessonEssayQuestionEntity]: ...


class ILessonChunkRepository(Protocol):
    async def replace_for_lesson(
        self, lesson_id: UUID, chunks: list[LessonChunkEntity]
    ) -> None: ...

    async def delete_for_lesson(self, lesson_id: UUID) -> None: ...

    async def search(
        self,
        embedding: list[float],
        embedding_model: str,
        candidate_limit: int,
    ) -> list[LessonChunkMatch]: ...


class ILessonIndexQueue(Protocol):
    async def enqueue_index(self, lesson_id: UUID, source_hash: str) -> None: ...


class ILessonHomeworkGateway(Protocol):
    async def count_active_by_lesson(self, lesson_id: UUID) -> int: ...

    async def count_active_by_lessons(
        self, lesson_ids: list[UUID]
    ) -> dict[UUID, int]: ...

    async def list_homeworks(self, *, lesson_id: UUID | None = None) -> list: ...
