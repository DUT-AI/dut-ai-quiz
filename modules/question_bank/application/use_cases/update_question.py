from uuid import UUID, uuid4

from modules.question_bank.application.dtos import QuestionUpdateDTO
from modules.question_bank.application.services import QuestionEmbeddingService
from modules.question_bank.domain.entities import QuestionEntity, QuestionOptionEntity
from modules.question_bank.domain.interfaces import (
    IAttemptRescorer,
    IQuestionAttemptReader,
    IQuestionRepository,
)


class UpdateQuestionUseCase:
    def __init__(
        self,
        question_repo: IQuestionRepository,
        att_repo: IQuestionAttemptReader,
        rescore_use_case: IAttemptRescorer,
        question_embedding: QuestionEmbeddingService,
    ) -> None:
        self._question_repo = question_repo
        self._att_repo = att_repo
        self._rescore_use_case = rescore_use_case
        self._question_embedding = question_embedding

    async def execute(
        self, question_id: UUID, payload: QuestionUpdateDTO
    ) -> QuestionEntity | None:
        entity = await self._question_repo.get(question_id, for_update=True)
        if not entity:
            return None

        data = payload.model_dump(exclude_unset=True)
        for k, v in data.items():
            if k == "options" and v is not None:
                options = [
                    QuestionOptionEntity(
                        id=opt.get("id") or str(uuid4()).split("-")[0],
                        text=opt.get("text", ""),
                        is_correct=opt.get("is_correct", False),
                        fixed=opt.get("fixed", False),
                    )
                    for opt in v
                ]
                setattr(entity, k, options)
            else:
                setattr(entity, k, v)

        if entity.embedding is None or {"content", "options"} & data.keys():
            await self._question_embedding.prepare(entity)

        updated = await self._question_repo.update(entity)
        if updated:
            attempt_ids = await self._att_repo.list_completed_ids_by_question_id(
                question_id
            )
            if attempt_ids:
                for aid in attempt_ids:
                    await self._rescore_use_case.execute(attempt_id=aid)

        return updated
