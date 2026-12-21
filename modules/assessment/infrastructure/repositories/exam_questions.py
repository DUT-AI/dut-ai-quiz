from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from modules.assessment.domain.interfaces import IExamQuestionRepository
from modules.assessment.infrastructure.models import ExamQuestion
from modules.question_bank.domain.entities import QuestionEntity
from modules.question_bank.domain.interfaces import IQuestionRepository


class ExamQuestionRepository(IExamQuestionRepository):
    def __init__(
        self,
        session: AsyncSession,
        question_repo: IQuestionRepository,
    ) -> None:
        self._s = session
        self._question_repo = question_repo

    async def list_question_ids_ordered(self, exam_id: UUID) -> list[UUID]:
        r = await self._s.execute(
            select(ExamQuestion.question_id, ExamQuestion.position)
            .where(ExamQuestion.exam_id == exam_id)
            .order_by(ExamQuestion.position, ExamQuestion.id)
        )
        return [row[0] for row in r.all()]

    async def replace_all(self, exam_id: UUID, question_ids: list[UUID]) -> None:
        await self._s.execute(
            delete(ExamQuestion).where(ExamQuestion.exam_id == exam_id)
        )
        for pos, qid in enumerate(question_ids):
            self._s.add(ExamQuestion(exam_id=exam_id, question_id=qid, position=pos))
        await self._s.flush()

    async def load_questions_ordered(self, exam_id: UUID) -> list[QuestionEntity]:
        ids = await self.list_question_ids_ordered(exam_id)
        if not ids:
            return []
        questions = await self._question_repo.get_by_ids(ids)
        by_id = {q.id: q for q in questions}
        return [by_id[i] for i in ids if i in by_id]
