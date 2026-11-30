from uuid import UUID, uuid4

from core.utils.datetime_utils import now_ict
from modules.question_bank.application.dtos import TagCreateDTO
from modules.question_bank.domain.entities import TagEntity
from modules.question_bank.domain.interfaces import ITagRepository


class ListTagsUseCase:
    def __init__(self, tag_repo: ITagRepository) -> None:
        self._tag_repo = tag_repo

    async def execute(self) -> list[TagEntity]:
        return await self._tag_repo.list_all()


class CreateTagUseCase:
    def __init__(self, tag_repo: ITagRepository) -> None:
        self._tag_repo = tag_repo

    async def execute(self, payload: TagCreateDTO) -> TagEntity:
        entity = TagEntity(
            id=uuid4(),
            name=payload.name,
            created_at=now_ict(),
        )
        return await self._tag_repo.add(entity)


class DeleteTagUseCase:
    def __init__(self, tag_repo: ITagRepository) -> None:
        self._tag_repo = tag_repo

    async def execute(self, tag_id: UUID) -> None:
        await self._tag_repo.delete(tag_id)
