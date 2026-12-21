from uuid import UUID

from core.config import app_settings
from core.exceptions import NotFoundException
from modules.learning.application.dtos import (
    ExerciseItemDTO,
    ExternalLessonListOutDTO,
    ExternalLessonSummaryDTO,
    LessonExercisesMetadataOutDTO,
    LessonMetadataOutDTO,
)
from modules.learning.domain.interfaces import (
    ILessonEssayQuestionRepository,
    ILessonHomeworkGateway,
    ILessonRepository,
    ILessonVideoRepository,
)
from modules.question_bank.domain.entities import PoolType
from modules.question_bank.domain.interfaces import IQuestionRepository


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
        lesson_ids = [lesson.id for lesson in lessons]
        coding_counts = await self._homework_repo.count_active_by_lessons(lesson_ids)
        game_counts = await self._question_repo.count_by_lessons_and_pool(
            lesson_ids, PoolType.GAME
        )

        base_url = app_settings.frontend_url.rstrip("/")
        items: list[ExternalLessonSummaryDTO] = []
        for lesson in lessons:
            coding_count = coding_counts.get(lesson.id, 0)
            game_count = game_counts.get(lesson.id, 0)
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
