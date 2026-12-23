from __future__ import annotations

import re
from datetime import UTC, datetime
from uuid import UUID

from loguru import logger
from redis.asyncio import Redis

from core.config import app_settings, pdf_settings
from core.exceptions import AppException
from core.storage.interface import IS3Client
from modules.pdf_import.application.services import PDFAIParserService
from modules.pdf_import.domain.interfaces import (
    IDraftQuestionReviewRepository,
    IImportSessionRepository,
)

MINIO_URL_PATTERN = re.compile(
    r"https?://[^\s\"']+/(?:ssd/)?uploads/pdf-images/[^\s\"']+"
)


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
    def __init__(self, draft_repo: IDraftQuestionReviewRepository) -> None:
        self._draft_repo = draft_repo

    async def execute(
        self,
        import_session_id: UUID,
        offset: int = 0,
        limit: int = 50,
    ) -> list[dict]:
        return await self._draft_repo.list_drafts_by_session(
            import_session_id,
            offset=offset,
            limit=limit,
        )


class ApproveQuestionUseCase:
    def __init__(
        self,
        draft_repo: IDraftQuestionReviewRepository,
        redis: Redis,
    ) -> None:
        self._draft_repo = draft_repo
        self._redis = redis

    async def execute(
        self,
        question_id: UUID,
        admin_id: int,
        updated_content: str | None = None,
        updated_solution: str | None = None,
        updated_difficulty: str | None = None,
        updated_lesson_id: UUID | None = None,
    ) -> dict:
        draft = await self._draft_repo.get_draft(question_id)
        if not draft:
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

        await self._draft_repo.approve_draft(
            question_id,
            updated_content=updated_content,
            updated_solution=updated_solution,
            updated_difficulty=updated_difficulty,
            updated_lesson_id=updated_lesson_id,
        )
        await self._redis.delete(lock_key)
        return {"ok": True, "question_id": str(question_id), "status": "PUBLIC"}


class RejectQuestionUseCase:
    def __init__(
        self,
        draft_repo: IDraftQuestionReviewRepository,
        redis: Redis,
        s3_client: IS3Client,
    ) -> None:
        self._draft_repo = draft_repo
        self._redis = redis
        self._s3 = s3_client

    async def execute(self, question_id: UUID, admin_id: int) -> dict:
        draft = await self._draft_repo.get_draft(question_id)
        if not draft:
            return {"ok": False, "error": "Câu hỏi không tồn tại hoặc không ở DRAFT"}

        image_urls = MINIO_URL_PATTERN.findall(draft.get("content") or "")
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

        await self._draft_repo.delete_draft(question_id)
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
    def __init__(
        self,
        draft_repo: IDraftQuestionReviewRepository,
        ai_parser: PDFAIParserService,
    ) -> None:
        self._draft_repo = draft_repo
        self._ai = ai_parser

    async def execute(
        self,
        question_id: UUID,
        admin_hint: str = "",
    ) -> dict:
        question = await self._draft_repo.get_question(question_id)
        if not question:
            return {"ok": False, "error": "Câu hỏi không tồn tại"}

        options_dicts = [dict(opt) for opt in (question.get("options") or [])]
        try:
            new_solution = await self._ai.regenerate_solution(
                content=question["content"],
                options=options_dicts,
                admin_hint=admin_hint,
            )
            await self._draft_repo.update_solution(
                question_id,
                new_solution,
                is_ai_generated=True,
            )
            return {
                "ok": True,
                "question_id": str(question_id),
                "solution": new_solution,
            }
        except RuntimeError as exc:
            return {"ok": False, "error": str(exc)}


class AcquireLockUseCase:
    def __init__(
        self,
        draft_repo: IDraftQuestionReviewRepository,
        redis: Redis,
    ) -> None:
        self._draft_repo = draft_repo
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
        await self._draft_repo.set_review_lock(question_id, admin_id, datetime.now(UTC))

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
