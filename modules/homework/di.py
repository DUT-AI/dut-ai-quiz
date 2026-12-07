from dishka import Provider, Scope, alias, provide
from redis.asyncio import Redis

from core.storage import IS3Client
from modules.homework.application.use_cases import (
    ArchiveHomeworkUseCase,
    CreateHomeworkUseCase,
    GetHomeworkAttachmentUrlUseCase,
    GetHomeworkSubmissionDownloadUrlUseCase,
    GetHomeworkUseCase,
    GetMyHomeworkSubmissionUseCase,
    ListCompletedHomeworkMembersUseCase,
    ListHomeworkSubmissionsForSyncUseCase,
    ListHomeworkSubmissionsUseCase,
    ListHomeworksUseCase,
    ListMyHomeworkSubmissionsUseCase,
    ListMyHomeworksUseCase,
    PauseHomeworkRubricUseCase,
    PresignHomeworkSubmissionUseCase,
    RetryHomeworkRubricUseCase,
    RetryHomeworkSubmissionUseCase,
    SubmitHomeworkUseCase,
    UpdateHomeworkUseCase,
)
from modules.homework.domain.interfaces import (
    IHomeworkEvaluationQueue,
    IHomeworkRepository,
)
from modules.homework.infrastructure.adapters.arq_homework_queue import (
    ArqHomeworkEvaluationQueue,
)
from modules.homework.infrastructure.repositories.homeworks import HomeworkRepository
from modules.identity.domain.interfaces import IManageService
from modules.learning.domain.interfaces import ILessonHomeworkGateway, ILessonRepository


class HomeworkProvider(Provider):
    """Dishka provider for the homework domain (API delivery layer)."""

    homework_repo = provide(
        HomeworkRepository,
        scope=Scope.REQUEST,
        provides=IHomeworkRepository,
    )
    lesson_homework_gateway = alias(
        source=IHomeworkRepository,
        provides=ILessonHomeworkGateway,
    )

    @provide(scope=Scope.APP)
    def homework_queue(self, redis: Redis) -> IHomeworkEvaluationQueue:
        return ArqHomeworkEvaluationQueue(redis)

    @provide(scope=Scope.REQUEST)
    def list_homeworks_uc(self, repo: IHomeworkRepository) -> ListHomeworksUseCase:
        return ListHomeworksUseCase(repo)

    @provide(scope=Scope.REQUEST)
    def list_my_homeworks_uc(self, repo: IHomeworkRepository) -> ListMyHomeworksUseCase:
        return ListMyHomeworksUseCase(repo)

    @provide(scope=Scope.REQUEST)
    def get_homework_uc(self, repo: IHomeworkRepository) -> GetHomeworkUseCase:
        return GetHomeworkUseCase(repo)

    @provide(scope=Scope.REQUEST)
    def create_homework_uc(
        self,
        repo: IHomeworkRepository,
        storage: IS3Client,
        queue: IHomeworkEvaluationQueue,
    ) -> CreateHomeworkUseCase:
        return CreateHomeworkUseCase(repo, storage, queue)

    @provide(scope=Scope.REQUEST)
    def update_homework_uc(
        self,
        repo: IHomeworkRepository,
        storage: IS3Client,
        queue: IHomeworkEvaluationQueue,
    ) -> UpdateHomeworkUseCase:
        return UpdateHomeworkUseCase(repo, storage, queue)

    @provide(scope=Scope.REQUEST)
    def archive_homework_uc(self, repo: IHomeworkRepository) -> ArchiveHomeworkUseCase:
        return ArchiveHomeworkUseCase(repo)

    @provide(scope=Scope.REQUEST)
    def retry_homework_rubric_uc(
        self,
        repo: IHomeworkRepository,
        queue: IHomeworkEvaluationQueue,
    ) -> RetryHomeworkRubricUseCase:
        return RetryHomeworkRubricUseCase(repo, queue)

    @provide(scope=Scope.REQUEST)
    def pause_homework_rubric_uc(
        self,
        repo: IHomeworkRepository,
        queue: IHomeworkEvaluationQueue,
    ) -> PauseHomeworkRubricUseCase:
        return PauseHomeworkRubricUseCase(repo, queue)

    @provide(scope=Scope.REQUEST)
    def presign_submission_uc(
        self,
        repo: IHomeworkRepository,
        storage: IS3Client,
    ) -> PresignHomeworkSubmissionUseCase:
        return PresignHomeworkSubmissionUseCase(repo, storage)

    @provide(scope=Scope.REQUEST)
    def submit_homework_uc(
        self,
        repo: IHomeworkRepository,
        storage: IS3Client,
        queue: IHomeworkEvaluationQueue,
        lesson_repo: ILessonRepository,
    ) -> SubmitHomeworkUseCase:
        return SubmitHomeworkUseCase(repo, storage, queue, lesson_repo)

    @provide(scope=Scope.REQUEST)
    def get_my_submission_uc(
        self, repo: IHomeworkRepository
    ) -> GetMyHomeworkSubmissionUseCase:
        return GetMyHomeworkSubmissionUseCase(repo)

    @provide(scope=Scope.REQUEST)
    def list_my_submissions_uc(
        self, repo: IHomeworkRepository
    ) -> ListMyHomeworkSubmissionsUseCase:
        return ListMyHomeworkSubmissionsUseCase(repo)

    @provide(scope=Scope.REQUEST)
    def list_submissions_uc(
        self,
        repo: IHomeworkRepository,
        manage_service: IManageService,
    ) -> ListHomeworkSubmissionsUseCase:
        return ListHomeworkSubmissionsUseCase(repo, manage_service)

    @provide(scope=Scope.REQUEST)
    def retry_submission_uc(
        self,
        repo: IHomeworkRepository,
        queue: IHomeworkEvaluationQueue,
    ) -> RetryHomeworkSubmissionUseCase:
        return RetryHomeworkSubmissionUseCase(repo, queue)

    @provide(scope=Scope.REQUEST)
    def get_attachment_url_uc(
        self,
        repo: IHomeworkRepository,
        storage: IS3Client,
    ) -> GetHomeworkAttachmentUrlUseCase:
        return GetHomeworkAttachmentUrlUseCase(repo, storage)

    @provide(scope=Scope.REQUEST)
    def get_submission_download_url_uc(
        self,
        repo: IHomeworkRepository,
        storage: IS3Client,
    ) -> GetHomeworkSubmissionDownloadUrlUseCase:
        return GetHomeworkSubmissionDownloadUrlUseCase(repo, storage)

    @provide(scope=Scope.REQUEST)
    def list_completed_members_uc(
        self,
        repo: IHomeworkRepository,
        lesson_repo: ILessonRepository,
    ) -> ListCompletedHomeworkMembersUseCase:
        return ListCompletedHomeworkMembersUseCase(repo, lesson_repo)

    @provide(scope=Scope.REQUEST)
    def list_submissions_for_sync_uc(
        self,
        repo: IHomeworkRepository,
        lesson_repo: ILessonRepository,
    ) -> ListHomeworkSubmissionsForSyncUseCase:
        return ListHomeworkSubmissionsForSyncUseCase(repo, lesson_repo)
