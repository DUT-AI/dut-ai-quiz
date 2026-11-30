from uuid import UUID

from modules.question_bank.application.dtos import QuestionListQueryDTO
from modules.question_bank.domain.entities import QuestionEntity
from modules.question_bank.domain.interfaces import IQuestionRepository


class GetQuestionUseCase:
    def __init__(self, question_repo: IQuestionRepository) -> None:
        self._question_repo = question_repo

    async def execute(self, question_id: UUID) -> QuestionEntity | None:
        return await self._question_repo.get(question_id)


class ListQuestionsUseCase:
    def __init__(self, question_repo: IQuestionRepository) -> None:
        self._question_repo = question_repo

    async def execute(self, query: QuestionListQueryDTO) -> list[QuestionEntity]:
        return await self._question_repo.list_all(
            pool_type=query.pool_type,
            difficulty=query.difficulty,
            lesson_id=query.lesson_id,
            tag=query.tag,
            import_session_id=query.import_session_id,
            status=query.status,
            related_questions=query.related_questions,
            search=query.search,
            offset=query.offset,
            limit=query.limit,
        )

    async def count(self, query: QuestionListQueryDTO) -> int:
        return await self._question_repo.count(
            pool_type=query.pool_type,
            difficulty=query.difficulty,
            lesson_id=query.lesson_id,
            tag=query.tag,
            import_session_id=query.import_session_id,
            status=query.status,
            related_questions=query.related_questions,
            search=query.search,
        )
