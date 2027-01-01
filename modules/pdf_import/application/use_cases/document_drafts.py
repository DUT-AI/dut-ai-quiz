from datetime import datetime
from hashlib import sha256
from uuid import uuid4

from core.database import IUnitOfWork
from core.exceptions import AppException
from core.utils.datetime_utils import now_utc
from modules.learning.domain.interfaces import ILessonRepository
from modules.pdf_import.application.dtos import DocumentDraftsDTO
from modules.pdf_import.domain.entities import ImportSessionEntity, ImportSessionStatus
from modules.pdf_import.domain.interfaces import IImportSessionRepository
from modules.question_bank.application.services import QuestionEmbeddingService
from modules.question_bank.domain.entities import (
    QuestionEntity,
    QuestionOptionEntity,
    QuestionStatus,
)
from modules.question_bank.domain.interfaces import IQuestionRepository, ITagRepository


class QueueDocumentDraftsUseCase:
    def __init__(
        self,
        sessions: IImportSessionRepository,
        questions: IQuestionRepository,
        lessons: ILessonRepository,
        uow: IUnitOfWork,
        tags: ITagRepository,
        embeddings: QuestionEmbeddingService,
    ) -> None:
        self.sessions = sessions
        self.questions = questions
        self.lessons = lessons
        self.uow = uow
        self.tags = tags
        self.embeddings = embeddings

    async def execute(self, data: DocumentDraftsDTO, user_id: int) -> int:
        now = now_utc()
        count = len(data.questions)
        session = ImportSessionEntity(
            id=data.import_session_id,
            user_id=user_id,
            payload_hash=sha256(data.model_dump_json().encode()).hexdigest(),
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
                or existing.payload_hash != session.payload_hash
                or existing.total_questions != count
            ):
                raise AppException("Mã đợt nhập đã được sử dụng cho yêu cầu khác.", 409)
            return existing.total_questions

        try:
            await self._save_drafts(data, user_id, now)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        return count

    async def _save_drafts(
        self, data: DocumentDraftsDTO, user_id: int, now: datetime
    ) -> None:
        if data.lesson_id and not await self.lessons.get(data.lesson_id):
            raise AppException("Bài học không tồn tại.", 404)
        names = {name for item in data.questions for name in item.tags}
        tags = {tag.name: tag.id for tag in await self.tags.list_all()} if names else {}
        if names - tags.keys():
            raise AppException("Có tag chưa tồn tại. Hãy kiểm tra danh sách tag.", 400)

        drafts = [
            QuestionEntity(
                id=uuid4(),
                content=item.content,
                options=[
                    QuestionOptionEntity.from_dict(opt.model_dump())
                    for opt in item.options
                ],
                pool_type=item.pool_type or data.pool_type,
                difficulty=item.difficulty,
                solution=item.solution,
                tags=[tags[name] for name in dict.fromkeys(item.tags)],
                lesson_id=data.lesson_id,
                created_by=user_id,
                created_at=now,
                status=QuestionStatus.DRAFT,
                import_session_id=data.import_session_id,
            )
            for item in data.questions
        ]
        await self.embeddings.prepare_many(drafts)
        await self.questions.add_drafts(drafts)
