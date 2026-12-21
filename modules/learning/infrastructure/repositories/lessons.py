from uuid import UUID

from sqlalchemy import column, delete, func, or_, select, table
from sqlalchemy.ext.asyncio import AsyncSession

from modules.learning.domain.entities import LessonEntity
from modules.learning.domain.interfaces import ILessonRepository
from modules.learning.infrastructure.models.lesson import Lesson

_comments_table = table("comments", column("target_id"))


class LessonRepository(ILessonRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_all(self) -> list[LessonEntity]:
        stmt = select(Lesson).order_by(Lesson.order.asc(), Lesson.created_at.asc())
        result = await self._session.execute(stmt)
        return [m.to_entity() for m in result.scalars().all()]

    async def search_paginated(
        self,
        *,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[LessonEntity], int]:
        base_stmt = select(Lesson)
        count_stmt = select(func.count(Lesson.id))

        if search and search.strip():
            term = f"%{search.strip()}%"
            condition = or_(
                Lesson.name.ilike(term),
                Lesson.slug.ilike(term),
            )
            base_stmt = base_stmt.where(condition)
            count_stmt = count_stmt.where(condition)

        total = int(await self._session.scalar(count_stmt) or 0)
        offset = (page - 1) * page_size
        items_stmt = (
            base_stmt.order_by(Lesson.order.asc(), Lesson.created_at.asc())
            .offset(offset)
            .limit(page_size)
        )
        result = await self._session.execute(items_stmt)
        items = [m.to_entity() for m in result.scalars().all()]
        return items, total

    async def get(self, lesson_id: UUID) -> LessonEntity | None:
        stmt = select(Lesson).where(Lesson.id == lesson_id)
        result = await self._session.execute(stmt)
        m = result.scalar_one_or_none()
        return m.to_entity() if m else None

    async def get_by_slug(self, slug: str) -> LessonEntity | None:
        stmt = select(Lesson).where(Lesson.slug == slug)
        result = await self._session.execute(stmt)
        m = result.scalar_one_or_none()
        return m.to_entity() if m else None

    async def get_by_identifier(self, identifier: str) -> LessonEntity | None:
        raw = identifier.strip()
        if not raw:
            return None

        clean_name = raw.replace("-", " ").replace("_", " ")
        conditions = [
            Lesson.slug == raw,
            Lesson.slug == raw.lower(),
            Lesson.name.ilike(raw),
            Lesson.name.ilike(clean_name),
        ]
        try:
            val_uuid = UUID(raw)
            conditions.append(Lesson.id == val_uuid)
        except ValueError:
            pass

        stmt = select(Lesson).where(or_(*conditions)).limit(1)
        result = await self._session.execute(stmt)
        m = result.scalar_one_or_none()
        return m.to_entity() if m else None

    async def add(self, entity: LessonEntity) -> LessonEntity:
        m = Lesson.from_entity(entity)
        self._session.add(m)
        await self._session.flush()
        await self._session.refresh(m)
        return m.to_entity()

    async def update(self, entity: LessonEntity) -> LessonEntity:
        stmt = select(Lesson).where(Lesson.id == entity.id)
        result = await self._session.execute(stmt)
        m = result.scalar_one_or_none()
        if m:
            m.name = entity.name
            m.description = entity.description
            m.content_md = entity.content_md or ""
            m.order = entity.order
            m.slug = entity.slug
            m.module_id = entity.module_id
            await self._session.flush()
            await self._session.refresh(m)
            return m.to_entity()
        return entity

    async def bulk_update_order(
        self, items: list[tuple[UUID, int, UUID | None]]
    ) -> None:
        if not items:
            return
        ids = [lesson_id for lesson_id, _, _ in items]
        result = await self._session.execute(select(Lesson).where(Lesson.id.in_(ids)))
        by_id = {m.id: m for m in result.scalars().all()}
        for lesson_id, order, module_id in items:
            model = by_id.get(lesson_id)
            if model is not None:
                model.order = order
                model.module_id = module_id
        await self._session.flush()

    async def delete(self, entity: LessonEntity) -> None:
        await self._session.execute(
            delete(_comments_table).where(_comments_table.c.target_id == entity.id)
        )
        await self._session.execute(delete(Lesson).where(Lesson.id == entity.id))
        await self._session.flush()
