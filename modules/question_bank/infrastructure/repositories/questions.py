from uuid import UUID, uuid4

from sqlalchemy import column, delete, func, or_, select, table, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from modules.question_bank.domain.entities import (
    Difficulty,
    DuplicateStatus,
    PoolType,
    QuestionEntity,
    QuestionStatus,
)
from modules.question_bank.domain.interfaces import (
    IQuestionRepository,
    QuestionSimilarityMatch,
)
from modules.question_bank.infrastructure.models.question import Question
from modules.question_bank.infrastructure.models.tag import Tag

_exam_questions_table = table("exam_questions", column("id"), column("question_id"))


class QuestionRepository(IQuestionRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def _resolve_tag_names(
        self, tag_ids_list: list[list[UUID]]
    ) -> dict[UUID, str]:
        unique_ids = set()
        for ids in tag_ids_list:
            if ids:
                unique_ids.update(ids)
        if not unique_ids:
            return {}
        stmt = select(Tag.id, Tag.name).where(Tag.id.in_(unique_ids))
        res = await self._s.execute(stmt)
        return {row.id: row.name for row in res}

    @staticmethod
    def _coerce_tag_uuids(tags: list) -> list[UUID]:
        tag_uuids: list[UUID] = []
        for t in tags:
            if isinstance(t, str):
                try:
                    tag_uuids.append(UUID(t))
                except ValueError:
                    pass
            elif isinstance(t, UUID):
                tag_uuids.append(t)
        return tag_uuids

    async def _resolve_tag_filter(self, tag: str) -> UUID | None:
        try:
            return UUID(tag)
        except ValueError:
            tag_stmt = select(Tag.id).where(Tag.name == tag)
            tag_res = await self._s.execute(tag_stmt)
            return tag_res.scalar_one_or_none()

    async def get(
        self, question_id: UUID, *, for_update: bool = False
    ) -> QuestionEntity | None:
        stmt = select(Question).where(Question.id == question_id)
        if for_update:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        r = await self._s.execute(stmt)
        model = r.scalar_one_or_none()
        if not model:
            return None
        if for_update:
            # Preserve tag UUIDs when writing the entity back.
            return model.to_entity()
        tag_map = await self._resolve_tag_names([model.tags])
        entity = model.to_entity()
        entity.tags = [tag_map[tid] for tid in model.tags if tid in tag_map]
        return entity

    async def get_by_ids(self, question_ids: list[UUID]) -> list[QuestionEntity]:
        if not question_ids:
            return []
        r = await self._s.execute(select(Question).where(Question.id.in_(question_ids)))
        models = list(r.scalars().all())
        if not models:
            return []
        tag_map = await self._resolve_tag_names([m.tags for m in models])
        entities = []
        for m in models:
            ent = m.to_entity()
            ent.tags = [tag_map[tid] for tid in m.tags if tid in tag_map]
            entities.append(ent)
        return entities

    async def list_all(
        self,
        *,
        pool_type: PoolType | None = None,
        difficulty: Difficulty | None = None,
        lesson_id: UUID | None = None,
        import_session_id: UUID | None = None,
        tag: str | None = None,
        status: QuestionStatus | None = None,
        related_questions: bool | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 50,
    ) -> list[QuestionEntity]:
        PublicQuestion = aliased(Question)
        distance = Question.embedding.cosine_distance(PublicQuestion.embedding)
        has_dup_exists = (
            select(1)
            .where(
                PublicQuestion.status == "PUBLIC",
                PublicQuestion.id != Question.id,
                PublicQuestion.embedding.is_not(None),
                PublicQuestion.embedding_model == Question.embedding_model,
                (1 - distance) >= 0.85,
            )
            .exists()
        )

        stmt = select(Question, has_dup_exists.label("has_duplicate"))
        if related_questions:
            stmt = stmt.where(has_dup_exists)
        if pool_type is not None:
            stmt = stmt.where(Question.pool_type == pool_type)
        if difficulty is not None:
            stmt = stmt.where(Question.difficulty == difficulty)
        if lesson_id:
            stmt = stmt.where(Question.lesson_id == lesson_id)
        if import_session_id:
            stmt = stmt.where(Question.import_session_id == import_session_id)
        if status is not None:
            stmt = stmt.where(Question.status == status)
        if search:
            search_pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Question.content.ilike(search_pattern),
                    Question.solution.ilike(search_pattern),
                )
            )
        if tag:
            tag_uuid = await self._resolve_tag_filter(tag)
            stmt = stmt.where(
                func.array_position(Question.tags, tag_uuid or uuid4()).isnot(None)
            )

        stmt = (
            stmt.order_by(Question.created_at.desc(), Question.id.desc())
            .offset(offset)
            .limit(limit)
        )
        r = await self._s.execute(stmt)
        rows = r.all()

        models = [row[0] for row in rows]
        tag_map = await self._resolve_tag_names([m.tags for m in models])

        entities = []
        for model, has_duplicate in rows:
            ent = model.to_entity()
            ent.tags = [tag_map[tid] for tid in model.tags if tid in tag_map]
            if has_duplicate:
                ent.duplicate_status = DuplicateStatus.POSSIBLE_DUPLICATE
            entities.append(ent)
        return entities

    async def count(
        self,
        *,
        pool_type: PoolType | None = None,
        difficulty: Difficulty | None = None,
        lesson_id: UUID | None = None,
        import_session_id: UUID | None = None,
        tag: str | None = None,
        status: QuestionStatus | None = None,
        related_questions: bool | None = None,
        search: str | None = None,
    ) -> int:
        stmt = select(func.count(Question.id))

        if related_questions:
            PublicQuestion = aliased(Question)
            distance = Question.embedding.cosine_distance(PublicQuestion.embedding)
            has_dup_exists = (
                select(1)
                .where(
                    PublicQuestion.status == "PUBLIC",
                    PublicQuestion.id != Question.id,
                    PublicQuestion.embedding.is_not(None),
                    PublicQuestion.embedding_model == Question.embedding_model,
                    (1 - distance) >= 0.85,
                )
                .exists()
            )
            stmt = stmt.where(has_dup_exists)

        if pool_type is not None:
            stmt = stmt.where(Question.pool_type == pool_type)
        if difficulty is not None:
            stmt = stmt.where(Question.difficulty == difficulty)
        if lesson_id:
            stmt = stmt.where(Question.lesson_id == lesson_id)
        if import_session_id:
            stmt = stmt.where(Question.import_session_id == import_session_id)
        if status is not None:
            stmt = stmt.where(Question.status == status)
        if search:
            search_pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Question.content.ilike(search_pattern),
                    Question.solution.ilike(search_pattern),
                )
            )
        if tag:
            tag_uuid = await self._resolve_tag_filter(tag)
            stmt = stmt.where(
                func.array_position(Question.tags, tag_uuid or uuid4()).isnot(None)
            )

        res = await self._s.execute(stmt)
        return res.scalar_one() or 0

    async def add(self, entity: QuestionEntity) -> QuestionEntity:
        model = Question.from_entity(entity)
        model.tags = self._coerce_tag_uuids(entity.tags)
        self._s.add(model)
        await self._s.flush()
        await self._s.refresh(model)

        tag_map = await self._resolve_tag_names([model.tags])
        res_entity = model.to_entity()
        res_entity.tags = [tag_map[tid] for tid in model.tags if tid in tag_map]
        return res_entity

    async def add_drafts(self, entities: list[QuestionEntity]) -> None:
        self._s.add_all([Question.from_entity(entity) for entity in entities])
        await self._s.flush()

    async def add_bulk(self, entities: list[QuestionEntity]) -> list[QuestionEntity]:
        models = []
        for e in entities:
            model = Question.from_entity(e)
            model.tags = self._coerce_tag_uuids(e.tags)
            models.append(model)

        self._s.add_all(models)
        await self._s.flush()
        for model in models:
            await self._s.refresh(model)

        tag_map = await self._resolve_tag_names([m.tags for m in models])
        res_entities = []
        for model in models:
            ent = model.to_entity()
            ent.tags = [tag_map[tid] for tid in model.tags if tid in tag_map]
            res_entities.append(ent)
        return res_entities

    async def update(self, entity: QuestionEntity) -> QuestionEntity:
        r = await self._s.execute(select(Question).where(Question.id == entity.id))
        model = r.scalar_one_or_none()
        if model:
            model.pool_type = entity.pool_type
            model.difficulty = entity.difficulty
            model.status = entity.status
            model.content = entity.content
            model.options = [opt.to_dict() for opt in entity.options]
            model.solution = entity.solution
            model.is_solution_ai_generated = entity.is_solution_ai_generated
            model.import_session_id = entity.import_session_id
            model.lesson_id = entity.lesson_id
            model.embedding = entity.embedding
            model.embedding_model = entity.embedding_model
            model.embedding_source_hash = entity.embedding_source_hash
            model.tags = self._coerce_tag_uuids(entity.tags)

            await self._s.flush()
            await self._s.refresh(model)

            tag_map = await self._resolve_tag_names([model.tags])
            res_entity = model.to_entity()
            res_entity.tags = [tag_map[tid] for tid in model.tags if tid in tag_map]
            return res_entity
        raise ValueError("Question not found")

    async def delete(self, entity: QuestionEntity) -> None:
        r = await self._s.execute(select(Question).where(Question.id == entity.id))
        model = r.scalar_one_or_none()
        if model:
            await self._s.delete(model)

    async def delete_bulk(self, question_ids: list[UUID]) -> int:
        if not question_ids:
            return 0
        stmt = (
            delete(Question).where(Question.id.in_(question_ids)).returning(Question.id)
        )
        res = await self._s.execute(stmt)
        return len(res.scalars().all())

    async def search_similar(
        self,
        *,
        embedding: list[float],
        embedding_model: str,
        pool_type: PoolType | None = None,
        candidate_limit: int = 50,
    ) -> list[QuestionSimilarityMatch]:
        distance = Question.embedding.cosine_distance(embedding)
        stmt = select(Question, (1 - distance).label("score")).where(
            Question.status == "PUBLIC",
            Question.embedding.is_not(None),
            Question.embedding_model == embedding_model,
        )
        if pool_type is not None:
            stmt = stmt.where(Question.pool_type == pool_type)
        stmt = stmt.order_by(distance).limit(candidate_limit)

        rows = (await self._s.execute(stmt)).all()
        models = [model for model, _ in rows]
        tag_map = await self._resolve_tag_names([model.tags for model in models])

        matches: list[QuestionSimilarityMatch] = []
        for model, score in rows:
            question = model.to_entity()
            question.tags = [
                tag_map[tag_id] for tag_id in model.tags if tag_id in tag_map
            ]
            matches.append(
                QuestionSimilarityMatch(question=question, score=float(score))
            )
        return matches

    async def count_by_lesson_and_pool(
        self,
        lesson_id: UUID,
        pool_type: PoolType | None = None,
    ) -> int:
        stmt = select(func.count(Question.id)).where(Question.lesson_id == lesson_id)
        if pool_type is not None:
            stmt = stmt.where(Question.pool_type == pool_type)
        return int(await self._s.scalar(stmt) or 0)

    async def count_by_lessons_and_pool(
        self,
        lesson_ids: list[UUID],
        pool_type: PoolType | None = None,
    ) -> dict[UUID, int]:
        if not lesson_ids:
            return {}
        stmt = (
            select(Question.lesson_id, func.count(Question.id))
            .where(Question.lesson_id.in_(lesson_ids))
            .group_by(Question.lesson_id)
        )
        if pool_type is not None:
            stmt = stmt.where(Question.pool_type == pool_type)
        rows = (await self._s.execute(stmt)).all()
        return {row[0]: int(row[1] or 0) for row in rows if row[0] is not None}

    async def reassign_lesson(
        self,
        source_lesson_id: UUID,
        target_lesson_id: UUID | None,
    ) -> int:
        stmt = (
            update(Question)
            .where(Question.lesson_id == source_lesson_id)
            .values(lesson_id=target_lesson_id)
        )
        res = await self._s.execute(stmt)
        await self._s.flush()
        return res.rowcount  # type: ignore[no-any-return]

    async def check_questions_in_exams(self, question_ids: list[UUID]) -> bool:
        if not question_ids:
            return False
        stmt = (
            select(func.count(_exam_questions_table.c.id))
            .where(_exam_questions_table.c.question_id.in_(question_ids))
            .limit(1)
        )
        count = await self._s.scalar(stmt)
        return bool(count and count > 0)
