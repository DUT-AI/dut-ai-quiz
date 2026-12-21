from uuid import UUID, uuid4

from core.exceptions import BadRequestException, NotFoundException
from core.utils.youtube import parse_youtube_url
from modules.learning.application.dtos import (
    LessonEssayQuestionCreateDTO,
    LessonVideoCreateDTO,
)
from modules.learning.application.services import LessonIndexScheduler
from modules.learning.domain.entities import (
    LessonEssayQuestionEntity,
    LessonVideoEntity,
)
from modules.learning.domain.interfaces import (
    ILessonEssayQuestionRepository,
    ILessonRepository,
    ILessonVideoRepository,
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
                raise BadRequestException(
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
