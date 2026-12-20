from loguru import logger

from core.utils import ict_to_utc
from modules.homework.application.dtos.homework import CodingSubmissionWebhookPayload
from modules.homework.domain import (
    GradeResult,
    HomeworkGradingRecord,
    SubmissionGradingRecord,
)
from modules.homework.infrastructure.adapters.manage_webhook import (
    send_manage_submission_webhook,
)


class ManageHomeworkSubmissionNotifier:
    """Dispatches raw coding webhook notifications to Manage upon grading finalization."""

    async def notify_graded(
        self,
        submission: SubmissionGradingRecord,
        homework: HomeworkGradingRecord,
        result: GradeResult,
    ) -> None:
        if not homework.lesson_slug:
            logger.debug(
                f"ℹ️ [Manage Notifier] Skip webhook for submission {submission.id}: "
                f"homework {homework.id} has no lesson_slug"
            )
            return

        payload = CodingSubmissionWebhookPayload(
            lesson_slug=homework.lesson_slug,
            submission_id=str(submission.id),
            user_id=submission.user_id,
            exercise_id=str(homework.id),
            exercise_title=homework.title,
            submitted_at=ict_to_utc(submission.submitted_at),
            grading_status="GRADED",
            score=float(result.score),
            attempt_number=submission.attempt_number,
            original_filename=submission.original_filename,
        )

        try:
            await send_manage_submission_webhook(
                payload,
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
                f"ℹ️ [Manage Notifier] Skip webhook for failed submission {submission.id}: "
                f"homework {homework.id} has no lesson_slug"
            )
            return

        payload = CodingSubmissionWebhookPayload(
            lesson_slug=homework.lesson_slug,
            submission_id=str(submission.id),
            user_id=submission.user_id,
            exercise_id=str(homework.id),
            exercise_title=homework.title,
            submitted_at=ict_to_utc(submission.submitted_at),
            grading_status="FAILED",
            score=None,
            attempt_number=submission.attempt_number,
            original_filename=submission.original_filename,
        )

        try:
            await send_manage_submission_webhook(
                payload,
                user_source=submission.user_source,
            )
        except Exception as exc:
            logger.warning(
                f"⚠️ [Manage Notifier] Error sending failed webhook for submission {submission.id}: {exc}"
            )
