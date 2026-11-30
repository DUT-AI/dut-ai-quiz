from loguru import logger

from modules.homework.domain import (
    GradeResult,
    HomeworkGradingRecord,
    SubmissionGradingRecord,
)
from modules.homework.domain.entities import SubmissionType
from modules.homework.infrastructure.adapters.manage_webhook import (
    send_manage_submission_webhook,
)


class ManageHomeworkSubmissionNotifier:
    """Dispatches webhook notifications to the external Manage service upon grading finalization."""

    async def notify_graded(
        self,
        submission: SubmissionGradingRecord,
        homework: HomeworkGradingRecord,
        result: GradeResult,
    ) -> None:
        if not homework.lesson_slug:
            logger.debug(
                f"ℹ️ [Manage Notifier] Skip webhook for submission {submission.id}: homework {homework.id} has no lesson_slug"
            )
            return

        is_passed = bool(result.score >= 7.0)

        details = {
            "submission_id": str(submission.id),
            "attempt_number": submission.attempt_number,
            "original_filename": submission.original_filename,
            "exercise_id": str(homework.id),
            "exercise_title": homework.title,
            "score": result.score,
            "score_details": result.score_details,
        }

        try:
            await send_manage_submission_webhook(
                lesson_slug=homework.lesson_slug,
                user_id=submission.user_id,
                submission_type=SubmissionType.CODING,
                submitted_at=submission.submitted_at,
                is_passed=is_passed,
                exercise_id=str(homework.id),
                exercise_title=homework.title,
                submission_id=str(submission.id),
                attempt_number=submission.attempt_number,
                score=result.score,
                original_filename=submission.original_filename,
                details=details,
                user_source=submission.user_source,
            )
        except Exception as exc:
            logger.warning(
                f"⚠️ [Manage Notifier] Error sending graded webhook for submission {submission.id}: {exc}"
            )

    async def notify_failed(
        self,
        submission: SubmissionGradingRecord,
        homework: HomeworkGradingRecord,
        error: str,
    ) -> None:
        if not homework.lesson_slug:
            logger.debug(
                f"ℹ️ [Manage Notifier] Skip webhook for failed submission {submission.id}: homework {homework.id} has no lesson_slug"
            )
            return

        details = {
            "submission_id": str(submission.id),
            "attempt_number": submission.attempt_number,
            "original_filename": submission.original_filename,
            "exercise_id": str(homework.id),
            "exercise_title": homework.title,
            "score": 0.0,
            "error": error,
        }

        try:
            await send_manage_submission_webhook(
                lesson_slug=homework.lesson_slug,
                user_id=submission.user_id,
                submission_type=SubmissionType.CODING,
                submitted_at=submission.submitted_at,
                is_passed=False,
                exercise_id=str(homework.id),
                exercise_title=homework.title,
                submission_id=str(submission.id),
                attempt_number=submission.attempt_number,
                score=0.0,
                original_filename=submission.original_filename,
                details=details,
                user_source=submission.user_source,
            )
        except Exception as exc:
            logger.warning(
                f"⚠️ [Manage Notifier] Error sending failed webhook for submission {submission.id}: {exc}"
            )
