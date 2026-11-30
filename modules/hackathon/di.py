from dishka import Provider, Scope, provide
from redis.asyncio import Redis

from core.storage import IS3Client
from modules.hackathon.application.services.hackathon_leaderboard import (
    HackathonLeaderboardAppService,
)
from modules.hackathon.application.use_cases.crud_hackathon import (
    CreateHackathonUseCase,
    DeleteHackathonUseCase,
    GetHackathonUseCase,
    ListHackathonsUseCase,
    UpdateHackathonUseCase,
)
from modules.hackathon.application.use_cases.crud_task import (
    CreateHackathonTaskUseCase,
    DeleteHackathonTaskUseCase,
    GetHackathonTaskUseCase,
    ListHackathonTasksUseCase,
    UpdateHackathonTaskUseCase,
)
from modules.hackathon.application.use_cases.submissions.cancel_submission import (
    CancelSubmissionUseCase,
)
from modules.hackathon.application.use_cases.submissions.get_submission_logs import (
    GetSubmissionLogsUseCase,
)
from modules.hackathon.application.use_cases.submissions.list_submissions import (
    ListSubmissionsUseCase,
)
from modules.hackathon.application.use_cases.submissions.presign_submit import (
    PresignSubmitUseCase,
)
from modules.hackathon.application.use_cases.submissions.submit_task import (
    SubmitTaskUseCase,
)
from modules.hackathon.application.use_cases.submissions.view_hackathon_leaderboard import (
    ViewHackathonLeaderboardUseCase,
)
from modules.hackathon.application.use_cases.team_registration.cancel_registration import (
    CancelRegistrationUseCase,
)
from modules.hackathon.application.use_cases.team_registration.create_team import (
    CreateTeamUseCase,
)
from modules.hackathon.application.use_cases.team_registration.get_registration_status import (
    GetRegistrationStatusUseCase,
)
from modules.hackathon.application.use_cases.team_registration.join_team import (
    JoinTeamUseCase,
)
from modules.hackathon.application.use_cases.team_registration.leave_team import (
    LeaveTeamUseCase,
)
from modules.hackathon.application.use_cases.team_registration.list_registrations import (
    ListRegistrationsUseCase,
)
from modules.hackathon.application.use_cases.team_registration.register_individual import (
    RegisterIndividualUseCase,
)
from modules.hackathon.application.use_cases.team_registration.review_registration import (
    ReviewRegistrationUseCase,
)
from modules.hackathon.domain.interfaces import (
    IHackathonEventSubscriber,
    IHackathonLeaderboardCache,
    IHackathonRegistrationRepository,
    IHackathonRepository,
    IHackathonSubmissionRepository,
    IHackathonSubmissionStore,
    IHackathonTaskRepository,
    IHackathonTeamRepository,
    ISubmissionQueue,
)
from modules.hackathon.domain.services.hackathon_leaderboard import (
    HackathonLeaderboardDomainService,
)
from modules.hackathon.infrastructure.adapters.arq_submission_queue import (
    ArqSubmissionQueue,
)
from modules.hackathon.infrastructure.adapters.minio_submission_store import (
    MinIOHackathonSubmissionStore,
)
from modules.hackathon.infrastructure.adapters.redis_event_subscriber import (
    RedisHackathonEventSubscriber,
)
from modules.hackathon.infrastructure.adapters.redis_leaderboard_cache import (
    RedisHackathonLeaderboardCache,
)
from modules.hackathon.infrastructure.repositories.hackathons import (
    HackathonRegistrationRepository,
    HackathonRepository,
    HackathonSubmissionRepository,
    HackathonTaskRepository,
    HackathonTeamRepository,
)


class HackathonProvider(Provider):
    """Dishka provider for the hackathon domain (API delivery layer)."""

    hackathon_repo = provide(
        HackathonRepository,
        scope=Scope.REQUEST,
        provides=IHackathonRepository,
    )
    hackathon_task_repo = provide(
        HackathonTaskRepository,
        scope=Scope.REQUEST,
        provides=IHackathonTaskRepository,
    )
    hackathon_team_repo = provide(
        HackathonTeamRepository,
        scope=Scope.REQUEST,
        provides=IHackathonTeamRepository,
    )
    hackathon_registration_repo = provide(
        HackathonRegistrationRepository,
        scope=Scope.REQUEST,
        provides=IHackathonRegistrationRepository,
    )
    hackathon_submission_repo = provide(
        HackathonSubmissionRepository,
        scope=Scope.REQUEST,
        provides=IHackathonSubmissionRepository,
    )

    @provide(scope=Scope.APP)
    def hackathon_leaderboard_cache(self, redis: Redis) -> IHackathonLeaderboardCache:
        return RedisHackathonLeaderboardCache(redis, ttl=5)

    @provide(scope=Scope.APP)
    def hackathon_event_subscriber(self, redis: Redis) -> IHackathonEventSubscriber:
        return RedisHackathonEventSubscriber(redis)

    @provide(scope=Scope.APP)
    def hackathon_submission_store(
        self, s3_client: IS3Client
    ) -> IHackathonSubmissionStore:
        return MinIOHackathonSubmissionStore(s3_client)

    @provide(scope=Scope.APP)
    def submission_queue(self, redis: Redis) -> ISubmissionQueue:
        return ArqSubmissionQueue(redis)

    leaderboard_domain_service = provide(
        HackathonLeaderboardDomainService, scope=Scope.REQUEST
    )
    leaderboard_app_service = provide(
        HackathonLeaderboardAppService, scope=Scope.REQUEST
    )

    create_hackathon_uc = provide(CreateHackathonUseCase, scope=Scope.REQUEST)
    list_hackathons_uc = provide(ListHackathonsUseCase, scope=Scope.REQUEST)
    get_hackathon_uc = provide(GetHackathonUseCase, scope=Scope.REQUEST)
    update_hackathon_uc = provide(UpdateHackathonUseCase, scope=Scope.REQUEST)
    delete_hackathon_uc = provide(DeleteHackathonUseCase, scope=Scope.REQUEST)

    create_task_uc = provide(CreateHackathonTaskUseCase, scope=Scope.REQUEST)
    list_tasks_uc = provide(ListHackathonTasksUseCase, scope=Scope.REQUEST)
    get_task_uc = provide(GetHackathonTaskUseCase, scope=Scope.REQUEST)
    update_task_uc = provide(UpdateHackathonTaskUseCase, scope=Scope.REQUEST)
    delete_task_uc = provide(DeleteHackathonTaskUseCase, scope=Scope.REQUEST)

    get_registration_status_uc = provide(
        GetRegistrationStatusUseCase, scope=Scope.REQUEST
    )
    register_individual_uc = provide(RegisterIndividualUseCase, scope=Scope.REQUEST)
    list_registrations_uc = provide(ListRegistrationsUseCase, scope=Scope.REQUEST)
    create_team_uc = provide(CreateTeamUseCase, scope=Scope.REQUEST)
    join_team_uc = provide(JoinTeamUseCase, scope=Scope.REQUEST)
    leave_team_uc = provide(LeaveTeamUseCase, scope=Scope.REQUEST)
    cancel_registration_uc = provide(CancelRegistrationUseCase, scope=Scope.REQUEST)
    review_registration_uc = provide(ReviewRegistrationUseCase, scope=Scope.REQUEST)

    cancel_submission_uc = provide(CancelSubmissionUseCase, scope=Scope.REQUEST)
    get_submission_logs_uc = provide(GetSubmissionLogsUseCase, scope=Scope.REQUEST)
    list_submissions_uc = provide(ListSubmissionsUseCase, scope=Scope.REQUEST)
    presign_submit_uc = provide(PresignSubmitUseCase, scope=Scope.REQUEST)
    submit_task_uc = provide(SubmitTaskUseCase, scope=Scope.REQUEST)
    view_leaderboard_uc = provide(ViewHackathonLeaderboardUseCase, scope=Scope.REQUEST)
