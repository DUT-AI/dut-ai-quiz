from dishka import Provider, Scope, provide
from redis.asyncio import Redis

from core.ai.interface import IEmbeddingService
from core.config import ai_settings
from core.storage import IS3Client
from modules.learning.application.ports import ILessonPdfRenderer
from modules.learning.application.services import (
    LessonChunker,
    LessonEmbeddingIndexer,
    LessonIndexScheduler,
)
from modules.learning.application.use_cases import (
    CreateLessonUseCase,
    CreateModuleUseCase,
    DeleteLessonUseCase,
    DeleteModuleUseCase,
    ExportLessonPdfUseCase,
    GetLessonBySlugUseCase,
    GetLessonDetailUseCase,
    GetLessonExercisesUseCase,
    GetLessonMetadataUseCase,
    GetRelatedLessonsUseCase,
    ImportNotionLessonUseCase,
    IndexAllLessonsUseCase,
    IndexLessonUseCase,
    ListLessonEssayQuestionsUseCase,
    ListLessonsUseCase,
    ListModulesUseCase,
    ReorderLessonsUseCase,
    ReorderModulesUseCase,
    SearchExternalLessonsUseCase,
    SyncLessonEssayQuestionsUseCase,
    SyncLessonVideosUseCase,
    UpdateLessonUseCase,
    UpdateModuleUseCase,
)
from modules.learning.domain.interfaces import (
    ILessonChunkRepository,
    ILessonEssayQuestionRepository,
    ILessonIndexQueue,
    ILessonRepository,
    ILessonVideoRepository,
    IModuleRepository,
)
from modules.learning.infrastructure.adapters import ArqLessonIndexQueue
from modules.learning.infrastructure.pdf.lesson_pdf_renderer import LessonPdfRenderer
from modules.learning.infrastructure.repositories import (
    LessonChunkRepository,
    LessonEssayQuestionRepository,
    LessonRepository,
    LessonVideoRepository,
    ModuleRepository,
)


class LearningProvider(Provider):
    """Dishka DI provider for the Learning domain."""

    scope = Scope.REQUEST

    # Repositories
    module_repo = provide(ModuleRepository, provides=IModuleRepository)
    lesson_repo = provide(LessonRepository, provides=ILessonRepository)
    lesson_video_repo = provide(LessonVideoRepository, provides=ILessonVideoRepository)
    lesson_essay_question_repo = provide(
        LessonEssayQuestionRepository, provides=ILessonEssayQuestionRepository
    )
    lesson_chunk_repo = provide(LessonChunkRepository, provides=ILessonChunkRepository)

    @provide(scope=Scope.APP)
    def get_lesson_pdf_renderer(self, storage: IS3Client) -> ILessonPdfRenderer:
        return LessonPdfRenderer(storage)

    # Queues & Services
    @provide(scope=Scope.APP)
    def get_lesson_index_queue(self, redis: Redis) -> ILessonIndexQueue:
        return ArqLessonIndexQueue(redis)

    @provide(scope=Scope.APP)
    def get_lesson_chunker(self) -> LessonChunker:
        return LessonChunker(
            target_tokens=ai_settings.lesson_chunk_target_tokens,
            max_tokens=ai_settings.lesson_chunk_max_tokens,
        )

    @provide(scope=Scope.APP)
    def get_lesson_index_scheduler(
        self,
        queue: ILessonIndexQueue,
        embedding_service: IEmbeddingService,
    ) -> LessonIndexScheduler:
        return LessonIndexScheduler(queue, embedding_service)

    lesson_embedding_indexer = provide(LessonEmbeddingIndexer)

    # Module Use Cases
    list_modules_uc = provide(ListModulesUseCase)
    create_module_uc = provide(CreateModuleUseCase)
    update_module_uc = provide(UpdateModuleUseCase)
    delete_module_uc = provide(DeleteModuleUseCase)
    reorder_modules_uc = provide(ReorderModulesUseCase)

    # Lesson Use Cases
    list_lessons_uc = provide(ListLessonsUseCase)
    create_lesson_uc = provide(CreateLessonUseCase)
    update_lesson_uc = provide(UpdateLessonUseCase)
    delete_lesson_uc = provide(DeleteLessonUseCase)
    reorder_lessons_uc = provide(ReorderLessonsUseCase)
    get_lesson_detail_uc = provide(GetLessonDetailUseCase)
    get_lesson_by_slug_uc = provide(GetLessonBySlugUseCase)
    export_lesson_pdf_uc = provide(ExportLessonPdfUseCase)
    get_lesson_metadata_uc = provide(GetLessonMetadataUseCase)
    get_lesson_exercises_uc = provide(GetLessonExercisesUseCase)
    search_external_lessons_uc = provide(SearchExternalLessonsUseCase)
    index_lesson_uc = provide(IndexLessonUseCase)
    index_all_lessons_uc = provide(IndexAllLessonsUseCase)
    list_lesson_essay_questions_uc = provide(ListLessonEssayQuestionsUseCase)
    sync_lesson_essay_questions_uc = provide(SyncLessonEssayQuestionsUseCase)
    sync_lesson_videos_uc = provide(SyncLessonVideosUseCase)
    import_notion_lesson_uc = provide(ImportNotionLessonUseCase)
    get_related_lessons_uc = provide(GetRelatedLessonsUseCase)
