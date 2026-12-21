from __future__ import annotations

from typing import Any
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from modules.pdf_import.domain.interfaces import IDraftQuestionReviewRepository
from modules.question_bank.domain.entities import (
    Difficulty,
    QuestionOptionEntity,
    QuestionStatus,
)

_questions_table = sa.table(
    "questions",
    sa.column("id"),
    sa.column("import_session_id"),
    sa.column("content"),
    sa.column("options"),
    sa.column("solution"),
    sa.column("difficulty"),
    sa.column("status"),
    sa.column("is_answer_ai_generated"),
    sa.column("is_solution_ai_generated"),
    sa.column("is_difficulty_ai_suggested"),
    sa.column("duplicate_status"),
    sa.column("duplicate_of_question_id"),
    sa.column("review_locked_by"),
    sa.column("review_locked_at"),
    sa.column("lesson_id"),
    sa.column("created_at"),
)


def _normalize_options(raw_options: Any) -> list[dict[str, Any]]:
    if not raw_options:
        return []
    return [QuestionOptionEntity.from_dict(opt).to_dict() for opt in raw_options]


def _enum_str(value: Any) -> Any:
    return value.value if hasattr(value, "value") else value


class DraftQuestionReviewRepository(IDraftQuestionReviewRepository):
    """Lightweight SQL table gateway for PDF-imported draft question reviews."""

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
            select(_questions_table)
            .where(
                _questions_table.c.import_session_id == import_session_id,
                _questions_table.c.status == QuestionStatus.DRAFT.value,
            )
            .order_by(_questions_table.c.created_at.asc())
            .offset(offset)
            .limit(limit)
        )
        rows = (await self._s.execute(stmt)).mappings().all()
        return [
            {
                "id": str(row["id"]),
                "content": row["content"],
                "options": _normalize_options(row["options"]),
                "solution": row["solution"],
                "difficulty": _enum_str(row["difficulty"]),
                "status": _enum_str(row["status"]),
                "is_answer_ai_generated": bool(row["is_answer_ai_generated"]),
                "is_solution_ai_generated": bool(row["is_solution_ai_generated"]),
                "is_difficulty_ai_suggested": bool(row["is_difficulty_ai_suggested"]),
                "duplicate_status": _enum_str(row["duplicate_status"]),
                "duplicate_of_question_id": (
                    str(row["duplicate_of_question_id"])
                    if row["duplicate_of_question_id"]
                    else None
                ),
                "review_locked_by": row["review_locked_by"],
                "lesson_id": str(row["lesson_id"]) if row["lesson_id"] else None,
                "created_at": (
                    row["created_at"].isoformat() if row["created_at"] else None
                ),
            }
            for row in rows
        ]

    async def get_draft(self, question_id: UUID) -> dict | None:
        stmt = select(_questions_table).where(
            _questions_table.c.id == question_id,
            _questions_table.c.status == QuestionStatus.DRAFT.value,
        )
        row = (await self._s.execute(stmt)).mappings().one_or_none()
        return dict(row) if row else None

    async def get_question(self, question_id: UUID) -> dict | None:
        stmt = select(_questions_table).where(_questions_table.c.id == question_id)
        row = (await self._s.execute(stmt)).mappings().one_or_none()
        return dict(row) if row else None

    async def approve_draft(
        self,
        question_id: UUID,
        *,
        updated_content: str | None = None,
        updated_solution: str | None = None,
        updated_difficulty: str | None = None,
        updated_lesson_id: UUID | None = None,
    ) -> bool:
        values: dict[str, Any] = {
            "status": QuestionStatus.PUBLIC.value,
            "review_locked_by": None,
            "review_locked_at": None,
        }
        if updated_content is not None:
            values["content"] = updated_content
        if updated_solution is not None:
            values["solution"] = updated_solution
        if updated_difficulty is not None:
            values["difficulty"] = Difficulty(updated_difficulty).value
        if updated_lesson_id is not None:
            values["lesson_id"] = updated_lesson_id

        stmt = (
            update(_questions_table)
            .where(
                _questions_table.c.id == question_id,
                _questions_table.c.status == QuestionStatus.DRAFT.value,
            )
            .values(**values)
            .returning(_questions_table.c.id)
        )
        updated_id = await self._s.scalar(stmt)
        await self._s.flush()
        return updated_id is not None

    async def delete_draft(self, question_id: UUID) -> bool:
        stmt = (
            delete(_questions_table)
            .where(
                _questions_table.c.id == question_id,
                _questions_table.c.status == QuestionStatus.DRAFT.value,
            )
            .returning(_questions_table.c.id)
        )
        deleted_id = await self._s.scalar(stmt)
        await self._s.flush()
        return deleted_id is not None

    async def update_solution(
        self,
        question_id: UUID,
        solution: str,
        *,
        is_ai_generated: bool = True,
    ) -> bool:
        stmt = (
            update(_questions_table)
            .where(_questions_table.c.id == question_id)
            .values(solution=solution, is_solution_ai_generated=is_ai_generated)
            .returning(_questions_table.c.id)
        )
        updated_id = await self._s.scalar(stmt)
        await self._s.flush()
        return updated_id is not None

    async def set_review_lock(
        self,
        question_id: UUID,
        admin_id: int,
        locked_at: object,
    ) -> None:
        stmt = (
            update(_questions_table)
            .where(_questions_table.c.id == question_id)
            .values(review_locked_by=admin_id, review_locked_at=locked_at)
        )
        await self._s.execute(stmt)
        await self._s.flush()
