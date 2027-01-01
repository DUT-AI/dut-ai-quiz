from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from modules.pdf_import.domain.interfaces import IDraftQuestionReviewRepository
from modules.question_bank.domain.entities import QuestionEntity, QuestionStatus
from modules.question_bank.infrastructure.models.question import Question


class DraftQuestionReviewRepository(IDraftQuestionReviewRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def list_drafts_by_session(
        self,
        import_session_id: UUID,
        *,
        offset: int = 0,
        limit: int = 50,
    ) -> list[dict]:
        stmt = (
            select(Question)
            .where(
                Question.import_session_id == import_session_id,
                Question.status == QuestionStatus.DRAFT,
            )
            .order_by(Question.created_at.asc(), Question.id.asc())
            .offset(offset)
            .limit(limit)
        )
        result = await self._s.execute(stmt)
        models = result.scalars().all()

        questions = []
        for m in models:
            entity = m.to_entity()
            questions.append(
                {
                    "id": str(entity.id),
                    "content": entity.content,
                    "options": [opt.to_dict() for opt in entity.options],
                    "solution": entity.solution,
                    "difficulty": entity.difficulty,
                    "status": entity.status,
                    "is_answer_ai_generated": entity.is_answer_ai_generated,
                    "is_solution_ai_generated": entity.is_solution_ai_generated,
                    "is_difficulty_ai_suggested": entity.is_difficulty_ai_suggested,
                    "duplicate_status": entity.duplicate_status,
                    "duplicate_of_question_id": (
                        str(entity.duplicate_of_question_id)
                        if entity.duplicate_of_question_id
                        else None
                    ),
                    "review_locked_by": entity.review_locked_by,
                    "lesson_id": str(entity.lesson_id) if entity.lesson_id else None,
                    "created_at": entity.created_at.isoformat(),
                }
            )
        return questions

    async def get_draft(
        self, question_id: UUID, *, for_update: bool = False
    ) -> QuestionEntity | None:
        stmt = select(Question).where(
            Question.id == question_id, Question.status == QuestionStatus.DRAFT
        )
        if for_update:
            stmt = stmt.with_for_update().execution_options(populate_existing=True)
        model = await self._s.scalar(stmt)
        return model.to_entity() if model else None

    async def get_question(self, question_id: UUID) -> QuestionEntity | None:
        model = await self._s.get(Question, question_id)
        return model.to_entity() if model else None

    async def approve_draft(self, draft: QuestionEntity) -> None:
        # get_draft(for_update=True) holds the row lock until the batch commits.
        await self._s.execute(
            update(Question)
            .where(Question.id == draft.id, Question.status == QuestionStatus.DRAFT)
            .values(
                content=draft.content,
                options=[option.to_dict() for option in draft.options],
                solution=draft.solution,
                difficulty=draft.difficulty,
                pool_type=draft.pool_type,
                lesson_id=draft.lesson_id,
                embedding=draft.embedding,
                embedding_model=draft.embedding_model,
                embedding_source_hash=draft.embedding_source_hash,
                status=QuestionStatus.PUBLIC,
                review_locked_by=None,
                review_locked_at=None,
            )
        )

    async def delete_draft(self, question_id: UUID) -> None:
        await self._s.execute(
            delete(Question).where(
                Question.id == question_id, Question.status == QuestionStatus.DRAFT
            )
        )

    async def update_solution(self, question_id: UUID, solution: str) -> None:
        await self._s.execute(
            update(Question)
            .where(Question.id == question_id)
            .values(solution=solution, is_solution_ai_generated=True)
        )

    async def set_review_lock(
        self, question_id: UUID, admin_id: int, locked_at: datetime
    ) -> None:
        await self._s.execute(
            update(Question)
            .where(Question.id == question_id, Question.status == QuestionStatus.DRAFT)
            .values(review_locked_by=admin_id, review_locked_at=locked_at)
        )
