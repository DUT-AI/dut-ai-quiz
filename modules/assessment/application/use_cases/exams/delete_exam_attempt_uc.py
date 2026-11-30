from uuid import UUID

from loguru import logger

from core.exceptions import AppException
from modules.assessment.application.dtos.exam_attempts import DeleteAttemptResponse
from modules.assessment.domain.interfaces import IAttemptRepository, IExamRepository


class DeleteExamAttemptUseCase:
    def __init__(
        self,
        exam_repo: IExamRepository,
        attempt_repo: IAttemptRepository,
    ):
        self._exam_repo = exam_repo
        self._attempt_repo = attempt_repo

    async def execute(
        self,
        exam_id: UUID,
        attempt_id: UUID,
        operator_user_id: int,
    ) -> DeleteAttemptResponse:
        exam = await self._exam_repo.get(exam_id)
        if not exam:
            raise AppException("Exam not found", 404)

        attempt = await self._attempt_repo.get(attempt_id)
        if not attempt or attempt.exam_id != exam_id:
            raise AppException("Attempt not found for this exam", 404)

        deleted = await self._attempt_repo.delete_attempt(attempt_id)
        if not deleted:
            raise AppException(
                "Attempt could not be deleted or already removed",
                404,
            )

        logger.info(
            f"AUDIT: Attempt {attempt_id} for user {attempt.user_id} in exam {exam_id} deleted by user {operator_user_id}"
        )

        return DeleteAttemptResponse(
            success=True,
            message="Attempt deleted successfully",
            deleted_attempt_id=attempt_id,
        )
