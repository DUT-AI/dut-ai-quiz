from uuid import UUID, uuid4

from core.config import app_settings
from core.exceptions import NotFoundException
from core.utils.datetime_utils import now_ict
from core.utils.string_utils import slugify_vietnamese
from core.utils.youtube import parse_youtube_url
from modules.learning.application.dtos import (
    ExerciseItemDTO,
    ExternalLessonListOutDTO,
    ExternalLessonSummaryDTO,
    LessonCreateDTO,
    LessonDeleteAction,
    LessonEssayQuestionCreateDTO,
    LessonExercisesMetadataOutDTO,
    LessonMetadataOutDTO,
    LessonReorderDTO,
    LessonUpdateDTO,
    LessonVideoCreateDTO,
)
from modules.learning.application.ports import ILessonPdfRenderer
from modules.learning.application.services import LessonIndexScheduler
from modules.learning.domain.entities import (
    LessonEntity,
    LessonEssayQuestionEntity,
    LessonVideoEntity,
)
from modules.learning.domain.interfaces import (
    ILessonEssayQuestionRepository,
    ILessonHomeworkGateway,
    ILessonRepository,
    ILessonVideoRepository,
)
from modules.question_bank.domain.entities import PoolType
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
            created_at=now_ict(),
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
                raise ValueError("Vui lòng chọn bài học đích để chuyển câu hỏi sang.")
            target_id = UUID(reassign_to_lesson_id)
            if target_id == source_id:
                raise ValueError("Bài học đích phải khác bài học cần xóa.")
            target_entity = await self._repo.get(target_id)
            if not target_entity:
                raise ValueError("Bài học đích không tồn tại.")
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
                    raise ValueError(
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
        for item in payload.items:
            entity = await self._repo.get(item.id)
            if entity:
                entity.order = item.order
                entity.module_id = item.module_id
                await self._repo.update(entity)


class GetLessonDetailUseCase:
    def __init__(
        self,
        lesson_repo: ILessonRepository,
        question_repo: IQuestionRepository,
        video_repo: ILessonVideoRepository,
        essay_question_repo: ILessonEssayQuestionRepository,
    ) -> None:
        self._lesson_repo = lesson_repo
        self._question_repo = question_repo
        self._video_repo = video_repo
        self._essay_question_repo = essay_question_repo

    async def execute(self, lesson_id: str, is_teacher: bool = False) -> dict | None:
        try:
            lid = UUID(lesson_id)
        except ValueError:
            return None

        lesson = await self._lesson_repo.get(lid)
        if not lesson:
            return None

        pool_type = None if is_teacher else PoolType.PRACTICE
        questions = await self._question_repo.list_all(
            lesson_id=lid, pool_type=pool_type
        )
        game_questions = await self._question_repo.list_all(
            lesson_id=lid, pool_type=PoolType.GAME, limit=1
        )
        has_game_questions = len(game_questions) > 0
        videos = await self._video_repo.list_by_lesson_id(lid)
        essay_questions = await self._essay_question_repo.list_by_lesson_id(lid)

        return {
            "id": lesson.id,
            "name": lesson.name,
            "description": lesson.description,
            "content_md": lesson.content_md,
            "order": lesson.order,
            "slug": lesson.slug,
            "module_id": lesson.module_id,
            "created_at": lesson.created_at,
            "questions": questions,
            "has_game_questions": has_game_questions,
            "videos": videos,
            "essay_questions": essay_questions,
        }


class GetLessonBySlugUseCase:
    def __init__(
        self,
        lesson_repo: ILessonRepository,
        question_repo: IQuestionRepository,
        video_repo: ILessonVideoRepository,
        essay_question_repo: ILessonEssayQuestionRepository,
    ) -> None:
        self._lesson_repo = lesson_repo
        self._question_repo = question_repo
        self._video_repo = video_repo
        self._essay_question_repo = essay_question_repo

    async def execute(self, slug: str) -> dict:
        lesson = await self._lesson_repo.get_by_slug(slug)
        if not lesson:
            raise NotFoundException("Lesson not found!")

        game_questions = await self._question_repo.list_all(
            pool_type=PoolType.GAME,
            lesson_id=lesson.id,
            limit=1,
        )
        has_game_questions = len(game_questions) > 0
        videos = await self._video_repo.list_by_lesson_id(lesson.id)
        essay_questions = await self._essay_question_repo.list_by_lesson_id(lesson.id)

        return {
            "id": lesson.id,
            "name": lesson.name,
            "description": lesson.description,
            "content_md": lesson.content_md,
            "order": lesson.order,
            "slug": lesson.slug,
            "created_at": lesson.created_at,
            "module_id": lesson.module_id,
            "has_game_questions": has_game_questions,
            "questions": [],
            "videos": videos,
            "essay_questions": essay_questions,
        }


class ExportLessonPdfUseCase:
    """Build a downloadable PDF from a lesson's saved Markdown content."""

    def __init__(
        self, lesson_repo: ILessonRepository, pdf_renderer: ILessonPdfRenderer
    ) -> None:
        self._lesson_repo = lesson_repo
        self._pdf_renderer = pdf_renderer

    async def execute(self, slug: str) -> bytes | None:
        lesson = await self._lesson_repo.get_by_slug(slug)
        if not lesson:
            return None
        return await self._pdf_renderer.render(lesson.name, lesson.content_md or "")


class GetLessonMetadataUseCase:
    def __init__(
        self,
        lesson_repo: ILessonRepository,
        homework_repo: ILessonHomeworkGateway,
        question_repo: IQuestionRepository,
    ) -> None:
        self._lesson_repo = lesson_repo
        self._homework_repo = homework_repo
        self._question_repo = question_repo

    async def execute(self, lesson_slug: str) -> LessonMetadataOutDTO:
        lesson = await self._lesson_repo.get_by_identifier(lesson_slug)
        if not lesson or not lesson.id:
            raise NotFoundException(
                f"Bài học '{lesson_slug}' không tồn tại trên hệ thống Quiz."
            )

        coding_count = await self._homework_repo.count_active_by_lesson(lesson.id)
        game_count = await self._question_repo.count_by_lesson_and_pool(
            lesson.id, PoolType.GAME
        )

        has_coding = coding_count > 0
        has_game = game_count > 0

        return LessonMetadataOutDTO(
            slug=lesson.slug or str(lesson.id),
            name=lesson.name,
            has_coding=has_coding,
            has_game=has_game,
            coding_count=coding_count,
            game_question_count=game_count,
            is_ready=has_coding or has_game,
        )


class SearchExternalLessonsUseCase:
    def __init__(
        self,
        lesson_repo: ILessonRepository,
        homework_repo: ILessonHomeworkGateway,
        question_repo: IQuestionRepository,
    ) -> None:
        self._lesson_repo = lesson_repo
        self._homework_repo = homework_repo
        self._question_repo = question_repo

    async def execute(
        self,
        *,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> ExternalLessonListOutDTO:
        lessons, total = await self._lesson_repo.search_paginated(
            search=search,
            page=page,
            page_size=page_size,
        )
        base_url = app_settings.frontend_url.rstrip("/")
        items: list[ExternalLessonSummaryDTO] = []
        for lesson in lessons:
            coding_count = await self._homework_repo.count_active_by_lesson(lesson.id)
            game_count = await self._question_repo.count_by_lesson_and_pool(
                lesson.id, PoolType.GAME
            )
            slug = lesson.slug or str(lesson.id)
            items.append(
                ExternalLessonSummaryDTO(
                    slug=slug,
                    name=lesson.name,
                    has_coding=coding_count > 0,
                    coding_count=coding_count,
                    has_game=game_count > 0,
                    game_question_count=game_count,
                    url=f"{base_url}/lessons/{slug}",
                )
            )

        return ExternalLessonListOutDTO(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )


class GetLessonExercisesUseCase:
    def __init__(
        self,
        lesson_repo: ILessonRepository,
        homework_repo: ILessonHomeworkGateway,
    ) -> None:
        self._lesson_repo = lesson_repo
        self._homework_repo = homework_repo

    async def execute(self, lesson_slug: str) -> LessonExercisesMetadataOutDTO:
        lesson = await self._lesson_repo.get_by_identifier(lesson_slug)
        if not lesson or not lesson.id:
            raise NotFoundException(
                f"Bài học '{lesson_slug}' không tồn tại trên hệ thống Quiz."
            )

        homeworks = await self._homework_repo.list_homeworks(lesson_id=lesson.id)
        active_homeworks = sorted(
            (hw for hw in homeworks if hw.id is not None),
            key=lambda hw: (hw.created_at, str(hw.id)),
        )
        exercises = [
            ExerciseItemDTO(
                id=hw.id,
                lesson_id=hw.lesson_id,
                title=hw.title,
                order_index=index,
                is_active=True,
                description=hw.description,
                created_at=hw.created_at,
                has_attachment=hw.attachment_key is not None,
                attachment_filename=None,
            )
            for index, hw in enumerate(active_homeworks)
        ]

        return LessonExercisesMetadataOutDTO(
            lesson_slug=lesson.slug or str(lesson.id),
            lesson_name=lesson.name,
            total_exercises=len(exercises),
            exercises=exercises,
        )


class IndexLessonUseCase:
    def __init__(
        self,
        lesson_repo: ILessonRepository,
        scheduler: LessonIndexScheduler,
    ) -> None:
        self._lesson_repo = lesson_repo
        self._scheduler = scheduler

    async def execute(self, lesson_id: UUID) -> dict | None:
        lesson = await self._lesson_repo.get(lesson_id)
        if lesson is None:
            return None
        queued = await self._scheduler.schedule(lesson)
        return {
            "lesson_id": lesson.id,
            "status": "queued" if queued else "disabled",
        }


class IndexAllLessonsUseCase:
    def __init__(
        self,
        lesson_repo: ILessonRepository,
        scheduler: LessonIndexScheduler,
    ) -> None:
        self._lesson_repo = lesson_repo
        self._scheduler = scheduler

    async def execute(self) -> dict:
        lessons = await self._lesson_repo.list_all()
        queued_count = 0
        for lesson in lessons:
            if lesson.content_md and lesson.content_md.strip():
                ok = await self._scheduler.schedule(lesson)
                if ok:
                    queued_count += 1
        return {
            "total_lessons": len(lessons),
            "queued_lessons": queued_count,
            "status": "queued",
        }


class ListLessonEssayQuestionsUseCase:
    def __init__(
        self,
        lesson_repo: ILessonRepository,
        essay_question_repo: ILessonEssayQuestionRepository,
    ) -> None:
        self._lesson_repo = lesson_repo
        self._essay_question_repo = essay_question_repo

    async def execute(self, lesson_id: UUID) -> list[LessonEssayQuestionEntity]:
        lesson = await self._lesson_repo.get(lesson_id)
        if not lesson:
            raise NotFoundException("Lesson not found!")

        return await self._essay_question_repo.list_by_lesson_id(lesson_id)


class SyncLessonEssayQuestionsUseCase:
    def __init__(
        self,
        lesson_repo: ILessonRepository,
        essay_question_repo: ILessonEssayQuestionRepository,
    ) -> None:
        self._lesson_repo = lesson_repo
        self._essay_question_repo = essay_question_repo

    async def execute(
        self, lesson_id: UUID, items: list[LessonEssayQuestionCreateDTO]
    ) -> list[LessonEssayQuestionEntity]:
        lesson = await self._lesson_repo.get(lesson_id)
        if not lesson:
            raise NotFoundException("Lesson not found!")

        entities: list[LessonEssayQuestionEntity] = []
        for index, item in enumerate(items):
            question_md = item.question_md.strip()
            answer_md = item.answer_md.strip()
            if not question_md or not answer_md:
                raise ValueError(
                    "Question and reference answer Markdown must not be empty"
                )

            entities.append(
                LessonEssayQuestionEntity(
                    id=item.id or uuid4(),
                    lesson_id=lesson_id,
                    question_md=question_md,
                    answer_md=answer_md,
                    order=index,
                )
            )

        return await self._essay_question_repo.replace_lesson_essay_questions(
            lesson_id, entities
        )


class SyncLessonVideosUseCase:
    def __init__(
        self,
        lesson_repo: ILessonRepository,
        video_repo: ILessonVideoRepository,
    ) -> None:
        self._lesson_repo = lesson_repo
        self._video_repo = video_repo

    async def execute(
        self, lesson_id: UUID, items: list[LessonVideoCreateDTO]
    ) -> list[LessonVideoEntity]:
        lesson = await self._lesson_repo.get(lesson_id)
        if not lesson:
            raise NotFoundException("Lesson not found!")

        new_entities: list[LessonVideoEntity] = []
        for index, item in enumerate(items):
            parsed = parse_youtube_url(item.url)
            order = item.order if item.order is not None and item.order >= 0 else index
            entity = LessonVideoEntity(
                id=uuid4(),
                lesson_id=lesson_id,
                title=item.title.strip(),
                url=item.url.strip(),
                youtube_video_id=parsed["video_id"],
                start_seconds=parsed["start_seconds"],
                order=order,
                description=item.description.strip() if item.description else "",
            )
            new_entities.append(entity)

        return await self._video_repo.replace_lesson_videos(lesson_id, new_entities)
