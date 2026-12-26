from uuid import uuid4

from core.database import IUnitOfWork
from core.exceptions import AppException
from core.utils.datetime_utils import now_ict
from modules.learning.domain.interfaces import ILessonRepository
from modules.pdf_import.application.dtos import DocumentDraftsDTO
from modules.pdf_import.domain.entities import ImportSessionEntity, ImportSessionStatus
from modules.pdf_import.domain.interfaces import IImportSessionRepository
from modules.question_bank.domain.entities import (
    Difficulty,
    QuestionEntity,
    QuestionOptionEntity,
    QuestionStatus,
)
from modules.question_bank.domain.interfaces import IQuestionRepository


class QueueDocumentDraftsUseCase:
    def __init__(
        self,
        sessions: IImportSessionRepository,
        questions: IQuestionRepository,
        lessons: ILessonRepository,
        uow: IUnitOfWork,
    ) -> None:
        self.sessions = sessions
        self.questions = questions
        self.lessons = lessons
        self.uow = uow

    async def execute(self, data: DocumentDraftsDTO, user_id: int) -> int:
        if data.lesson_id and not await self.lessons.get(data.lesson_id):
            raise AppException("Bài học không tồn tại.", 404)
        now = now_ict()
        count = len(data.questions)
        session = ImportSessionEntity(
            id=data.import_session_id,
            user_id=user_id,
            file_name=data.file_name,
            lesson_id=data.lesson_id,
            target_scope="LESSON" if data.lesson_id else "GLOBAL",
            status=ImportSessionStatus.COMPLETED,
            created_at=now,
            total_questions=count,
            processed_questions=count,
        )
        if not await self.sessions.create_once(session):
            existing = await self.sessions.get(session.id)
            if (
                not existing
                or existing.user_id != user_id
                or existing.lesson_id != data.lesson_id
            ):
                raise AppException("Mã nhập tài liệu đã được sử dụng.", 409)
            return existing.total_questions

        drafts = [
            QuestionEntity(
                id=uuid4(),
                content=item.content,
                options=[
                    QuestionOptionEntity.from_dict(opt.model_dump())
                    for opt in item.options
                ],
                pool_type=data.pool_type,
                difficulty=Difficulty.MEDIUM,
                solution=item.solution,
                tags=[],
                lesson_id=data.lesson_id,
                created_by=user_id,
                created_at=now,
                status=QuestionStatus.DRAFT,
                import_session_id=session.id,
            )
            for item in data.questions
        ]
        await self.questions.add_drafts(drafts)
        await self.uow.commit()
        return count
