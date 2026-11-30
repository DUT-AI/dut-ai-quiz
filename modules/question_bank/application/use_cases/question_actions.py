from uuid import UUID

from modules.question_bank.domain.interfaces import IQuestionRepository


class AnswerQuestionUseCase:
    """Validate a question answer and return correctness, correct option, and explanation."""

    def __init__(self, question_repo: IQuestionRepository) -> None:
        self._question_repo = question_repo

    async def execute(self, question_id: UUID, option_id: str) -> dict | None:
        q = await self._question_repo.get(question_id)
        if not q:
            return None

        correct_option_id = None
        for opt in q.options:
            if opt.is_correct:
                correct_option_id = opt.id
                break

        is_correct = correct_option_id is not None and option_id == correct_option_id
        return {
            "is_correct": is_correct,
            "correct_option_id": correct_option_id
            if correct_option_id is not None
            else "",
            "solution": q.solution,
        }


class DeleteQuestionUseCase:
    def __init__(self, question_repo: IQuestionRepository) -> None:
        self._question_repo = question_repo

    async def execute(self, question_id: UUID) -> bool:
        entity = await self._question_repo.get(question_id)
        if not entity:
            return False

        await self._question_repo.delete(entity)
        return True


class BulkDeleteQuestionsUseCase:
    def __init__(self, question_repo: IQuestionRepository) -> None:
        self._question_repo = question_repo

    async def execute(self, question_ids: list[UUID]) -> int:
        if not question_ids:
            return 0
        return await self._question_repo.delete_bulk(question_ids)
