from uuid import UUID

from core.exceptions import AppException
from modules.homework.domain.interfaces import IHomeworkRepository


class ArchiveHomeworkUseCase:
    def __init__(self, repository: IHomeworkRepository) -> None:
        self._repository = repository

    async def execute(self, homework_id: UUID) -> None:
        if not await self._repository.archive_homework(homework_id):
            raise AppException("Bài tập không tồn tại", 404)
