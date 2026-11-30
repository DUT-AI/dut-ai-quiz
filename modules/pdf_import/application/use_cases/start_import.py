from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any
from uuid import UUID

from loguru import logger

from core.utils.datetime_utils import now_ict
from modules.pdf_import.application.services import PDFAIParserService
from modules.pdf_import.domain.entities import ImportSessionEntity, ImportSessionStatus
from modules.pdf_import.domain.interfaces import IImportSessionRepository
from modules.question_bank.domain.entities import (
    Difficulty,
    DuplicateStatus,
    PoolType,
    QuestionEntity,
    QuestionOptionEntity,
    QuestionStatus,
)
from modules.question_bank.domain.interfaces import IQuestionRepository


class StartImportUseCase:
    def __init__(
        self,
        import_session_repo: IImportSessionRepository,
        question_repo: IQuestionRepository,
        ai_parser: PDFAIParserService,
    ) -> None:
        self._import_repo = import_session_repo
        self._question_repo = question_repo
        self._ai_parser = ai_parser

    async def execute(
        self,
        pdf_bytes: bytes,
        file_name: str,
        user_id: int,
        schedule_task: Callable[..., Any],
        lesson_id: UUID | None = None,
        target_scope: str = "LESSON",
    ) -> dict:
        validation = self._ai_parser.validate_pdf(pdf_bytes, file_name)
        if not validation.ok:
            return {
                "ok": False,
                "error": validation.error,
                "is_encrypted": validation.is_encrypted,
            }

        job_id = uuid.uuid4()
        entity = ImportSessionEntity(
            id=job_id,
            user_id=user_id,
            file_name=file_name,
            status=ImportSessionStatus.PROCESSING,
            lesson_id=lesson_id,
            target_scope=target_scope,
        )
        await self._import_repo.create(entity)

        schedule_task(
            self._run_import_pipeline,
            pdf_bytes=pdf_bytes,
            job_id=job_id,
            user_id=user_id,
            lesson_id=lesson_id,
        )

        return {"ok": True, "job_id": str(job_id), "status": "PROCESSING"}

    async def execute_with_password(
        self,
        pdf_bytes: bytes,
        file_name: str,
        password: str,
        user_id: int,
        schedule_task: Callable[..., Any],
        lesson_id: UUID | None = None,
        target_scope: str = "LESSON",
    ) -> dict:
        decrypted = self._ai_parser.try_decrypt_pdf(pdf_bytes, password)
        if decrypted is None:
            return {"ok": False, "error": "Mật khẩu PDF không đúng"}

        return await self.execute(
            pdf_bytes=decrypted,
            file_name=file_name,
            user_id=user_id,
            schedule_task=schedule_task,
            lesson_id=lesson_id,
            target_scope=target_scope,
        )

    async def _run_import_pipeline(
        self,
        pdf_bytes: bytes,
        job_id: UUID,
        user_id: int,
        lesson_id: UUID | None,
    ) -> None:
        job_str = str(job_id)
        logger.info(f"[Import {job_str}] Starting AI pipeline")

        try:
            parsed_questions = await self._ai_parser.parse_pdf_with_ai(
                pdf_bytes=pdf_bytes,
                job_id=job_str,
            )

            await self._import_repo.update_progress(
                job_id,
                total_questions=len(parsed_questions),
                processed_questions=0,
            )

            diff_map = {
                "EASY": Difficulty.EASY,
                "MEDIUM": Difficulty.MEDIUM,
                "HARD": Difficulty.HARD,
            }

            question_entities: list[QuestionEntity] = []
            for pq in parsed_questions:
                options = [
                    QuestionOptionEntity(
                        id=opt.id,
                        text=opt.text,
                        is_correct=opt.is_correct,
                        fixed=opt.fixed,
                    )
                    for opt in pq.options
                ]
                difficulty = diff_map.get(pq.difficulty.upper(), Difficulty.MEDIUM)

                entity = QuestionEntity(
                    id=uuid.uuid4(),
                    pool_type=PoolType.EXAM,
                    difficulty=difficulty,
                    content=pq.content,
                    options=options,
                    solution=pq.solution,
                    lesson_id=lesson_id,
                    tags=[],
                    created_by=user_id,
                    created_at=now_ict(),
                    status=QuestionStatus.DRAFT,
                    import_session_id=job_id,
                    is_answer_ai_generated=pq.is_answer_ai_generated,
                    is_solution_ai_generated=pq.is_solution_ai_generated,
                    is_difficulty_ai_suggested=pq.is_difficulty_ai_suggested,
                    duplicate_status=DuplicateStatus.UNIQUE,
                )
                question_entities.append(entity)

            if question_entities:
                await self._question_repo.add_bulk(question_entities)

            await self._import_repo.update_progress(
                job_id,
                total_questions=len(parsed_questions),
                processed_questions=len(parsed_questions),
            )
            await self._import_repo.update_status(
                job_id, ImportSessionStatus.COMPLETED.value
            )
            logger.info(
                f"[Import {job_str}] Completed — {len(parsed_questions)} DRAFT questions saved"
            )

        except Exception as exc:
            logger.exception(f"[Import {job_str}] Pipeline failed: {exc}")
            try:
                await self._import_repo.update_status(
                    job_id, ImportSessionStatus.FAILED.value, error_message=str(exc)
                )
            except Exception:
                pass
