from __future__ import annotations

import re
from datetime import UTC, datetime
from uuid import UUID

from loguru import logger
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import app_settings, pdf_settings
from core.exceptions import AppException
from core.storage.interface import IS3Client
from modules.learning.domain.interfaces import ILessonRepository
from modules.pdf_import.application.services import PDFAIParserService
from modules.pdf_import.domain.interfaces import IImportSessionRepository
from modules.question_bank.domain.entities import (
    Difficulty,
    PoolType,
    QuestionOptionEntity,
    QuestionStatus,
)
from modules.question_bank.infrastructure.models.question import Question

MINIO_URL_PATTERN = re.compile(r"https?://[^\s\"']+/uploads/pdf-images/[^\s\"']+")


class GetImportStatusUseCase:
    def __init__(self, import_session_repo: IImportSessionRepository) -> None:
        self._repo = import_session_repo

    async def execute(self, job_id: UUID, user_id: int) -> dict:
        entity = await self._repo.get(job_id)
        if not entity:
            raise AppException(message="Import session not found", status_code=404)
        return {
            "job_id": str(entity.id),
            "status": entity.status,
            "total_questions": entity.total_questions,
            "processed_questions": entity.processed_questions,
            "error_message": entity.error_message,
            "file_name": entity.file_name,
            "created_at": entity.created_at.isoformat(),
        }


class ReviewDraftQuestionsUseCase:
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def execute(
        self,
        import_session_id: UUID,
        offset: int = 0,
        limit: int = 50,
    ) -> list[dict]:
        stmt = (
            select(Question)
            .where(
                Question.import_session_id == import_session_id,
                Question.status == QuestionStatus.DRAFT,
            )
            .order_by(Question.created_at.asc())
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


class ApproveQuestionUseCase:
    def __init__(
        self,
        session: AsyncSession,
        redis: Redis,
        lessons: ILessonRepository,
    ) -> None:
        self._s = session
        self._redis = redis
        self._lessons = lessons

    async def execute(
        self,
        question_id: UUID,
        admin_id: int,
        updated_content: str | None = None,
        updated_solution: str | None = None,
        updated_difficulty: str | None = None,
        updated_lesson_id: UUID | None = None,
        updated_options: list[dict] | None = None,
        updated_pool_type: str | None = None,
        clear_lesson: bool = False,
    ) -> dict:
        r = await self._s.execute(
            select(Question).where(
                Question.id == question_id,
                Question.status == QuestionStatus.DRAFT,
            ).with_for_update()
        )
        model = r.scalar_one_or_none()
        if not model:
            return {
                "ok": False,
                "error": "Câu hỏi không tồn tại hoặc không ở trạng thái DRAFT",
            }

        lock_key = f"lock:question:{question_id}"
        lock_holder = await self._redis.get(lock_key)
        if lock_holder and int(lock_holder) != admin_id:
            return {
                "ok": False,
                "error": f"Câu hỏi đang được admin #{lock_holder} review. Vui lòng đợi.",
            }

        content = updated_content if updated_content is not None else model.content
        raw_options = (
            updated_options if updated_options is not None else model.options
        )
        options = [QuestionOptionEntity.from_dict(opt) for opt in raw_options]
        if (
            not content.strip()
            or len(options) < 2
            or any(not opt.text.strip() for opt in options)
        ):
            return {
                "ok": False,
                "error": "Hãy điền nội dung câu hỏi và ít nhất hai lựa chọn.",
            }
        if len({opt.id for opt in options}) != len(options):
            return {"ok": False, "error": "Các lựa chọn phải có mã riêng."}
        if not any(opt.is_correct for opt in options):
            return {"ok": False, "error": "Hãy chọn đáp án đúng trước khi duyệt."}
        if (
            updated_lesson_id is not None
            and updated_lesson_id != model.lesson_id
            and not await self._lessons.get(updated_lesson_id)
        ):
            return {"ok": False, "error": "Bài học đã chọn không còn tồn tại."}

        if updated_content is not None or updated_options is not None:
            model.embedding = None
            model.embedding_model = None
            model.embedding_source_hash = None
        if updated_options is not None:
            model.options = updated_options
        if updated_pool_type is not None:
            model.pool_type = PoolType(updated_pool_type)
        if updated_content is not None:
            model.content = updated_content
        if updated_solution is not None:
            model.solution = updated_solution
        if updated_difficulty is not None:
            model.difficulty = Difficulty(updated_difficulty)
        if updated_lesson_id is not None or clear_lesson:
            model.lesson_id = updated_lesson_id

        model.status = QuestionStatus.PUBLIC
        model.review_locked_by = None
        model.review_locked_at = None

        await self._s.flush()
        await self._redis.delete(lock_key)
        return {"ok": True, "question_id": str(question_id), "status": "PUBLIC"}


class RejectQuestionUseCase:
    def __init__(
        self, session: AsyncSession, redis: Redis, s3_client: IS3Client
    ) -> None:
        self._s = session
        self._redis = redis
        self._s3 = s3_client

    async def execute(self, question_id: UUID, admin_id: int) -> dict:
        r = await self._s.execute(
            select(Question).where(
                Question.id == question_id,
                Question.status == QuestionStatus.DRAFT,
            )
        )
        model = r.scalar_one_or_none()
        if not model:
            return {"ok": False, "error": "Câu hỏi không tồn tại hoặc không ở DRAFT"}

        image_urls = MINIO_URL_PATTERN.findall(model.content or "")
        for url in image_urls:
            try:
                key = self._extract_s3_key(url)
                if key:
                    self._s3.delete_object(
                        bucket=pdf_settings.pdf_upload_bucket, key=key
                    )
                    logger.info(f"Deleted MinIO object: {key}")
            except Exception as exc:
                logger.warning(f"Failed to delete MinIO image {url}: {exc}")

        await self._s.delete(model)
        lock_key = f"lock:question:{question_id}"
        await self._redis.delete(lock_key)
        return {"ok": True, "question_id": str(question_id), "deleted": True}

    def _extract_s3_key(self, url: str) -> str | None:
        try:
            bucket = pdf_settings.pdf_upload_bucket
            marker = f"/{bucket}/"
            idx = url.find(marker)
            if idx == -1:
                return None
            return url[idx + len(marker) :]
        except Exception:
            return None


class RegenerateSolutionUseCase:
    def __init__(self, session: AsyncSession, ai_parser: PDFAIParserService) -> None:
        self._s = session
        self._ai = ai_parser

    async def execute(
        self,
        question_id: UUID,
        admin_hint: str = "",
    ) -> dict:
        r = await self._s.execute(select(Question).where(Question.id == question_id))
        model = r.scalar_one_or_none()
        if not model:
            return {"ok": False, "error": "Câu hỏi không tồn tại"}

        options_dicts = [dict(opt) for opt in (model.options or [])]
        try:
            new_solution = await self._ai.regenerate_solution(
                content=model.content,
                options=options_dicts,
                admin_hint=admin_hint,
            )
            model.solution = new_solution
            model.is_solution_ai_generated = True
            await self._s.flush()
            return {
                "ok": True,
                "question_id": str(question_id),
                "solution": new_solution,
            }
        except RuntimeError as exc:
            return {"ok": False, "error": str(exc)}


class AcquireLockUseCase:
    def __init__(self, session: AsyncSession, redis: Redis) -> None:
        self._s = session
        self._redis = redis

    async def execute(self, question_id: UUID, admin_id: int) -> dict:
        lock_key = f"lock:question:{question_id}"
        ttl = app_settings.review_lock_ttl_seconds

        existing = await self._redis.get(lock_key)
        if existing and int(existing) != admin_id:
            return {
                "ok": False,
                "locked_by": int(existing),
                "error": f"Câu hỏi đang được admin #{existing} review",
            }

        await self._redis.setex(lock_key, ttl, str(admin_id))

        r = await self._s.execute(select(Question).where(Question.id == question_id))
        model = r.scalar_one_or_none()
        if model:
            model.review_locked_by = admin_id
            model.review_locked_at = datetime.now(UTC)
            await self._s.flush()

        return {
            "ok": True,
            "question_id": str(question_id),
            "locked_by": admin_id,
            "ttl_seconds": ttl,
        }


class HeartbeatLockUseCase:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def execute(self, question_id: UUID, admin_id: int) -> dict:
        lock_key = f"lock:question:{question_id}"
        ttl = app_settings.review_lock_ttl_seconds

        existing = await self._redis.get(lock_key)
        if not existing:
            await self._redis.setex(lock_key, ttl, str(admin_id))
            return {"ok": True, "renewed": True, "ttl_seconds": ttl}

        if int(existing) != admin_id:
            return {
                "ok": False,
                "error": f"Lock hiện thuộc về admin #{existing}",
            }

        await self._redis.expire(lock_key, ttl)
        return {"ok": True, "renewed": True, "ttl_seconds": ttl}
