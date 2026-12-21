from uuid import UUID

import sqlalchemy as sa
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from core.utils import ict_to_utc, now_utc
from modules.homework.application.dtos.homework import (
    CompletedHomeworkMemberOutDTO,
    HomeworkSubmissionSyncOutDTO,
)
from modules.homework.domain.entities import (
    HomeworkEntity,
    HomeworkSubmissionEntity,
    HomeworkSubmissionStatus,
)
from modules.homework.domain.interfaces import IHomeworkRepository
from modules.homework.infrastructure.models.homework import (
    Homework,
    HomeworkSubmission,
)

_lessons_table = sa.table("lessons", sa.column("id"))


class HomeworkRepository(IHomeworkRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_homeworks(
        self,
        lesson_id: UUID | None = None,
    ) -> list[HomeworkEntity]:
        stmt = select(Homework).where(Homework.archived_at.is_(None))
        if lesson_id is not None:
            stmt = stmt.where(Homework.lesson_id == lesson_id)
        stmt = stmt.order_by(Homework.created_at.desc())
        models = list((await self._session.scalars(stmt)).all())
        return [model.to_entity() for model in models]

    async def lesson_exists(self, lesson_id: UUID) -> bool:
        return (
            await self._session.scalar(
                select(_lessons_table.c.id).where(_lessons_table.c.id == lesson_id)
            )
            is not None
        )

    async def get_homework(self, homework_id: UUID) -> HomeworkEntity | None:
        model = await self._session.scalar(
            select(Homework).where(
                Homework.id == homework_id,
                Homework.archived_at.is_(None),
            )
        )
        if model is None:
            return None
        return model.to_entity()

    async def create_homework(self, homework: HomeworkEntity) -> HomeworkEntity:
        model = Homework(
            id=homework.id,
            lesson_id=homework.lesson_id,
            title=homework.title,
            description=homework.description,
            attachment_key=homework.attachment_key,
            created_by=homework.created_by,
            grading_status=homework.grading_status,
            grading_error=homework.grading_error,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return model.to_entity()

    async def update_homework(self, homework: HomeworkEntity) -> HomeworkEntity:
        model = await self._session.get(Homework, homework.id)
        if model is None:
            raise ValueError("Homework not found")
        grading_content_changed = (
            model.title != homework.title
            or model.description != homework.description
            or model.attachment_key != homework.attachment_key
        )
        model.title = homework.title
        model.lesson_id = homework.lesson_id
        model.description = homework.description
        model.attachment_key = homework.attachment_key
        if grading_content_changed:
            model.grading_rubric = None
            model.grading_status = "PENDING"
            model.grading_error = None
            model.grading_attempts = 0
            model.grading_started_at = None
            model.grading_retryable = True
        model.updated_at = now_utc()
        await self._session.flush()
        return model.to_entity()

    async def archive_homework(self, homework_id: UUID) -> bool:
        model = await self._session.get(Homework, homework_id)
        if model is None or model.archived_at is not None:
            return False
        model.archived_at = now_utc()
        await self._session.flush()
        return True

    async def reset_homework_grading(self, homework_id: UUID) -> HomeworkEntity:
        model = await self._session.get(Homework, homework_id)
        if model is None or model.archived_at is not None:
            raise ValueError("Homework not found")
        model.grading_rubric = None
        model.grading_status = "PENDING"
        model.grading_error = None
        model.grading_attempts = 0
        model.grading_started_at = None
        model.grading_retryable = True
        model.updated_at = now_utc()
        await self._session.flush()
        return model.to_entity()

    async def pause_homework_grading(
        self,
        homework_id: UUID,
        reason: str = "Đã tạm dừng tạo rubric theo yêu cầu giảng viên",
    ) -> HomeworkEntity:
        model = await self._session.get(Homework, homework_id)
        if model is None or model.archived_at is not None:
            raise ValueError("Homework not found")
        model.grading_status = "FAILED"
        model.grading_error = reason
        model.grading_attempts = 0
        model.grading_started_at = None
        model.grading_retryable = False
        model.updated_at = now_utc()
        await self._session.flush()
        return model.to_entity()

    async def create_submission(
        self, submission: HomeworkSubmissionEntity
    ) -> HomeworkSubmissionEntity:
        # Serialize attempts per homework/user even when the user is not assigned.
        await self._session.execute(
            select(
                func.pg_advisory_xact_lock(
                    func.hashtext(f"{submission.homework_id}:{submission.user_id}")
                )
            )
        )
        latest_attempt = await self._session.scalar(
            select(func.max(HomeworkSubmission.attempt_number)).where(
                HomeworkSubmission.homework_id == submission.homework_id,
                HomeworkSubmission.user_id == submission.user_id,
            )
        )
        model = HomeworkSubmission(
            id=submission.id,
            homework_id=submission.homework_id,
            user_id=submission.user_id,
            object_key=submission.object_key,
            original_filename=submission.original_filename,
            submitted_at=submission.submitted_at,
            is_late=submission.is_late,
            attempt_number=int(latest_attempt or 0) + 1,
            status=submission.status.value,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return model.to_entity()

    async def get_submission(
        self, submission_id: UUID
    ) -> HomeworkSubmissionEntity | None:
        model = await self._session.get(HomeworkSubmission, submission_id)
        return model.to_entity() if model else None

    async def get_latest_submission(
        self, homework_id: UUID, user_id: int
    ) -> HomeworkSubmissionEntity | None:
        model = await self._session.scalar(
            select(HomeworkSubmission)
            .where(
                HomeworkSubmission.homework_id == homework_id,
                HomeworkSubmission.user_id == user_id,
            )
            .order_by(HomeworkSubmission.attempt_number.desc())
            .limit(1)
        )
        return model.to_entity() if model else None

    async def list_my_submissions(
        self, homework_id: UUID, user_id: int
    ) -> list[HomeworkSubmissionEntity]:
        models = (
            await self._session.scalars(
                select(HomeworkSubmission)
                .where(
                    HomeworkSubmission.homework_id == homework_id,
                    HomeworkSubmission.user_id == user_id,
                )
                .order_by(HomeworkSubmission.attempt_number.desc())
            )
        ).all()
        return [model.to_entity() for model in models]

    async def retry_failed_submission(
        self,
        submission_id: UUID,
        allow_any_non_grading: bool = False,
    ) -> HomeworkSubmissionEntity | None:
        where_conditions = [HomeworkSubmission.id == submission_id]
        if allow_any_non_grading:
            where_conditions.append(
                HomeworkSubmission.status != HomeworkSubmissionStatus.GRADING.value
            )
        else:
            where_conditions.append(
                HomeworkSubmission.status == HomeworkSubmissionStatus.FAILED.value
            )

        model = await self._session.scalar(
            update(HomeworkSubmission)
            .where(*where_conditions)
            .values(
                status=HomeworkSubmissionStatus.GRADING.value,
                is_pass=None,
                score=None,
                feedback=None,
                score_details=None,
                plagiarism_info=None,
                is_plagiarized=False,
                plagiarized_from_user_id=None,
                grading_error=None,
                grading_attempts=0,
                grading_started_at=None,
                grading_retryable=True,
            )
            .returning(HomeworkSubmission)
        )
        if model is None:
            return None
        await self._session.flush()
        return model.to_entity()

    async def list_submissions(
        self, homework_id: UUID
    ) -> list[HomeworkSubmissionEntity]:
        models = (
            await self._session.scalars(
                select(HomeworkSubmission)
                .where(HomeworkSubmission.homework_id == homework_id)
                .order_by(
                    HomeworkSubmission.user_id,
                    HomeworkSubmission.attempt_number.desc(),
                )
            )
        ).all()
        return [model.to_entity() for model in models]

    async def list_completed_user_ids(self, homework_id: UUID) -> list[int]:
        stmt = (
            select(HomeworkSubmission.user_id)
            .distinct()
            .where(HomeworkSubmission.homework_id == homework_id)
            .order_by(HomeworkSubmission.user_id)
        )
        return [int(user_id) for user_id in (await self._session.scalars(stmt)).all()]

    async def list_completed_members_by_lesson(
        self, lesson_id: UUID
    ) -> list[CompletedHomeworkMemberOutDTO]:
        total_active = await self.count_active_by_lesson(lesson_id)
        if total_active == 0:
            return []

        stmt = (
            select(
                HomeworkSubmission.user_id,
                func.count(func.distinct(HomeworkSubmission.homework_id)).label(
                    "completed_exercises_count"
                ),
                func.count(HomeworkSubmission.id).label("submission_count"),
                func.max(HomeworkSubmission.score).label("max_score"),
                func.max(HomeworkSubmission.submitted_at).label("submitted_at"),
            )
            .join(Homework, Homework.id == HomeworkSubmission.homework_id)
            .where(
                Homework.lesson_id == lesson_id,
                Homework.archived_at.is_(None),
            )
            .group_by(HomeworkSubmission.user_id)
            .having(
                func.count(func.distinct(HomeworkSubmission.homework_id))
                >= total_active
            )
            .order_by(HomeworkSubmission.user_id)
        )
        rows = (await self._session.execute(stmt)).all()
        return [
            CompletedHomeworkMemberOutDTO(
                user_id=row.user_id,
                submission_count=int(row.submission_count or 0),
                max_score=float(row.max_score) if row.max_score is not None else None,
                submitted_at=row.submitted_at,
            )
            for row in rows
        ]

    async def count_submitters(self, homework_id: UUID) -> int:
        return int(
            await self._session.scalar(
                select(func.count(func.distinct(HomeworkSubmission.user_id))).where(
                    HomeworkSubmission.homework_id == homework_id
                )
            )
            or 0
        )

    async def count_active_by_lesson(self, lesson_id: UUID) -> int:
        stmt = select(func.count(Homework.id)).where(
            Homework.lesson_id == lesson_id,
            Homework.archived_at.is_(None),
        )
        return int(await self._session.scalar(stmt) or 0)

    async def count_active_by_lessons(self, lesson_ids: list[UUID]) -> dict[UUID, int]:
        if not lesson_ids:
            return {}
        stmt = (
            select(Homework.lesson_id, func.count(Homework.id))
            .where(
                Homework.lesson_id.in_(lesson_ids),
                Homework.archived_at.is_(None),
            )
            .group_by(Homework.lesson_id)
        )
        rows = (await self._session.execute(stmt)).all()
        return {row[0]: int(row[1] or 0) for row in rows if row[0] is not None}

    async def list_submissions_for_sync_by_lesson(
        self, lesson_id: UUID
    ) -> list[HomeworkSubmissionSyncOutDTO]:
        stmt = (
            select(HomeworkSubmission, Homework.title.label("exercise_title"))
            .join(Homework, Homework.id == HomeworkSubmission.homework_id)
            .where(
                Homework.lesson_id == lesson_id,
                Homework.archived_at.is_(None),
            )
            .order_by(HomeworkSubmission.submitted_at.asc())
        )
        results = (await self._session.execute(stmt)).all()
        output: list[HomeworkSubmissionSyncOutDTO] = []
        for row in results:
            sub = row[0]
            grading_status = str(
                sub.status.value if hasattr(sub.status, "value") else sub.status
            )
            score = (
                float(sub.score)
                if grading_status == HomeworkSubmissionStatus.GRADED.value
                and sub.score is not None
                else None
            )
            output.append(
                HomeworkSubmissionSyncOutDTO(
                    submission_id=str(sub.id),
                    user_id=sub.user_id,
                    exercise_id=str(sub.homework_id),
                    exercise_title=str(row[1]) if row[1] else None,
                    submitted_at=ict_to_utc(sub.submitted_at),
                    grading_status=grading_status,
                    score=score,
                    attempt_number=sub.attempt_number,
                    original_filename=sub.original_filename,
                )
            )
        return output
