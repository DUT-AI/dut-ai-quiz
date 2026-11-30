from uuid import UUID, uuid4

from core.exceptions import BadRequestException
from core.utils.datetime_utils import now_ict
from modules.learning.application.dtos import (
    ModuleCreateDTO,
    ModuleReorderDTO,
    ModuleUpdateDTO,
)
from modules.learning.domain.entities import ModuleEntity
from modules.learning.domain.interfaces import ILessonRepository, IModuleRepository


class ListModulesUseCase:
    def __init__(
        self, module_repo: IModuleRepository, lesson_repo: ILessonRepository
    ) -> None:
        self._module_repo = module_repo
        self._lesson_repo = lesson_repo

    async def execute(
        self,
        *,
        q: str | None = None,
        name: str | None = None,
        description: str | None = None,
        order: int | None = None,
        include_lessons: bool = True,
    ) -> list[dict]:
        modules = await self._module_repo.list_all(
            q=q,
            name=name,
            description=description,
            order=order,
        )

        if include_lessons:
            lessons = await self._lesson_repo.list_all()
            module_lessons: dict[UUID, list] = {}
            for lesson in lessons:
                if lesson.module_id:
                    module_lessons.setdefault(lesson.module_id, []).append(lesson)
        else:
            module_lessons = {}

        return [
            {
                "id": m.id,
                "name": m.name,
                "description": m.description,
                "order": m.order,
                "created_at": m.created_at,
                "lessons": module_lessons.get(m.id, []) if include_lessons else [],
            }
            for m in modules
        ]


class CreateModuleUseCase:
    def __init__(self, repo: IModuleRepository) -> None:
        self._repo = repo

    async def execute(self, payload: ModuleCreateDTO) -> ModuleEntity:
        existing = await self._repo.get_by_name(payload.name)
        if existing:
            raise BadRequestException("Module with this name already exists")

        entity = ModuleEntity(
            id=uuid4(),
            name=payload.name,
            description=payload.description,
            order=payload.order,
            created_at=now_ict(),
        )
        return await self._repo.add(entity)


class UpdateModuleUseCase:
    def __init__(self, repo: IModuleRepository) -> None:
        self._repo = repo

    async def execute(
        self, module_id: str, payload: ModuleUpdateDTO
    ) -> ModuleEntity | None:
        entity = await self._repo.get(UUID(module_id))
        if not entity:
            return None

        if payload.name is not None:
            existing = await self._repo.get_by_name(payload.name)
            if existing and existing.id != entity.id:
                raise BadRequestException("Module with this name already exists")
            entity.name = payload.name
        if payload.description is not None:
            entity.description = payload.description
        if payload.order is not None:
            entity.order = payload.order

        return await self._repo.update(entity)


class DeleteModuleUseCase:
    def __init__(self, repo: IModuleRepository) -> None:
        self._repo = repo

    async def execute(self, module_id: str) -> bool:
        entity = await self._repo.get(UUID(module_id))
        if not entity:
            return False

        await self._repo.delete(entity)
        return True


class ReorderModulesUseCase:
    def __init__(self, repo: IModuleRepository) -> None:
        self._repo = repo

    async def execute(self, payload: ModuleReorderDTO) -> None:
        for idx, module_id in enumerate(payload.module_ids):
            module = await self._repo.get(module_id)
            if module:
                module.order = idx
                await self._repo.update(module)
