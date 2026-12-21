from uuid import UUID, uuid4

from core.exceptions import BadRequestException
from core.utils.datetime_utils import now_utc
from core.utils.string_utils import slugify_vietnamese
from modules.learning.application.dtos import (
    LessonCreateDTO,
    LessonDeleteAction,
    LessonReorderDTO,
    LessonUpdateDTO,
)
from modules.learning.application.services import LessonIndexScheduler
from modules.learning.domain.entities import LessonEntity
from modules.learning.domain.interfaces import ILessonRepository
from modules.question_bank.domain.interfaces import IQuestionRepository


class ListLessonsUseCase:
    def __init__(self, repo: ILessonRepository) -> None:
        self._repo = repo

    async def execute(self) -> list[LessonEntity]:
        return await self._repo.list_all()


class CreateLessonUseCase:
    def __init__(
        self, repo: ILessonRepository, scheduler: LessonIndexScheduler
    ) -> None:
        self._repo = repo
        self._scheduler = scheduler

    async def execute(self, payload: LessonCreateDTO) -> LessonEntity:
        slug = payload.slug
        if not slug or not slug.strip():
            slug = slugify_vietnamese(payload.name)

        base_slug = slug
        counter = 1
        while await self._repo.get_by_slug(slug) is not None:
            slug = f"{base_slug}-{counter}"
            counter += 1

        entity = LessonEntity(
            id=uuid4(),
            name=payload.name,
            description=payload.description,
            content_md=payload.content_md or "",
            order=payload.order,
            slug=slug,
            module_id=payload.module_id,
            created_at=now_utc(),
        )
        saved = await self._repo.add(entity)
        await self._scheduler.schedule(saved)
        return saved


class UpdateLessonUseCase:
    def __init__(
        self, repo: ILessonRepository, scheduler: LessonIndexScheduler
    ) -> None:
        self._repo = repo
        self._scheduler = scheduler

    async def execute(
        self, lesson_id: str, payload: LessonUpdateDTO
    ) -> LessonEntity | None:
        entity = await self._repo.get(UUID(lesson_id))
        if not entity:
            return None

        if payload.name is not None:
            entity.name = payload.name
        if payload.description is not None:
            entity.description = payload.description
        if payload.content_md is not None:
            entity.content_md = payload.content_md
        if payload.order is not None:
            entity.order = payload.order
        if "module_id" in payload.model_fields_set:
            entity.module_id = payload.module_id

        slug_passed = "slug" in payload.model_fields_set
        should_update_slug = slug_passed or not entity.slug or not entity.slug.strip()

        if should_update_slug:
            slug = payload.slug if slug_passed else entity.slug
            if not slug or not slug.strip():
                slug = slugify_vietnamese(entity.name)

            base_slug = slug
            counter = 1
            while True:
                existing = await self._repo.get_by_slug(slug)
                if existing is None or existing.id == entity.id:
                    break
                slug = f"{base_slug}-{counter}"
                counter += 1
            entity.slug = slug

        saved = await self._repo.update(entity)
        if any(
            value is not None
            for value in (payload.name, payload.description, payload.content_md)
        ):
            await self._scheduler.schedule(saved)
        return saved


class DeleteLessonUseCase:
    def __init__(
        self,
        repo: ILessonRepository,
        question_repo: IQuestionRepository,
    ) -> None:
        self._repo = repo
        self._question_repo = question_repo

    async def execute(
        self,
        lesson_id: str,
        action: LessonDeleteAction = LessonDeleteAction.UNASSIGN,
        reassign_to_lesson_id: str | None = None,
    ) -> bool:
        source_id = UUID(lesson_id)
        entity = await self._repo.get(source_id)
        if not entity:
            return False

        if action == LessonDeleteAction.REASSIGN:
            if not reassign_to_lesson_id:
                raise BadRequestException(
                    "Vui lòng chọn bài học đích để chuyển câu hỏi sang."
                )
            target_id = UUID(reassign_to_lesson_id)
            if target_id == source_id:
                raise BadRequestException("Bài học đích phải khác bài học cần xóa.")
            target_entity = await self._repo.get(target_id)
            if not target_entity:
                raise BadRequestException("Bài học đích không tồn tại.")
            await self._question_repo.reassign_lesson(source_id, target_id)

        elif action == LessonDeleteAction.UNASSIGN:
            await self._question_repo.reassign_lesson(source_id, None)

        elif action == LessonDeleteAction.DELETE:
            questions = await self._question_repo.list_all(
                lesson_id=source_id, limit=5000
            )
            question_ids = [q.id for q in questions]
            if question_ids:
                in_exams = await self._question_repo.check_questions_in_exams(
                    question_ids
                )
                if in_exams:
                    raise BadRequestException(
                        "Không thể xóa các câu hỏi thuộc bài học này vì đã được sử dụng trong đề thi. "
                        "Vui lòng chọn 'Chuyển bài học' hoặc 'Gỡ liên kết' để bảo toàn dữ liệu đề thi."
                    )
                await self._question_repo.delete_bulk(question_ids)

        await self._repo.delete(entity)
        return True


class ReorderLessonsUseCase:
    def __init__(self, repo: ILessonRepository) -> None:
        self._repo = repo

    async def execute(self, payload: LessonReorderDTO) -> None:
        await self._repo.bulk_update_order(
            [(item.id, item.order, item.module_id) for item in payload.items]
        )
