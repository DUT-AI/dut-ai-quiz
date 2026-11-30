from dishka import Provider, Scope, alias, provide

from core.events import EventBus
from modules.assessment.application.handlers.attempt_handlers import (
    AttemptViolationHandler,
)
from modules.assessment.application.use_cases.attempts.attempt_use_case import (
    GetActiveAttemptUseCase,
    GetAttemptDetailUseCase,
    GetAttemptUseCase,
    ListExamAttemptsUseCase,
    ListUserAttemptsUseCase,
    PatchAttemptAnswersUseCase,
    RecordFocusEventUseCase,
)
from modules.assessment.application.use_cases.attempts.rescore_use_case import (
    RescoreAttemptUseCase,
)
from modules.assessment.application.use_cases.attempts.review_attempt_uc import (
    ReviewAttemptUseCase,
)
from modules.assessment.application.use_cases.attempts.start_attempt_use_case import (
    StartAttemptUseCase,
)
from modules.assessment.application.use_cases.attempts.submit_attempt_use_case import (
    SubmitAttemptUseCase,
)
from modules.assessment.application.use_cases.exams.delete_exam_attempt_uc import (
    DeleteExamAttemptUseCase,
)
from modules.assessment.application.use_cases.exams.exam_use_case import (
    CreateExamUseCase,
    DeleteExamUseCase,
    GetExamUseCase,
    ListExamQuestionsUseCase,
    ListExamsUseCase,
    SetExamQuestionsUseCase,
    UpdateExamUseCase,
)
from modules.assessment.application.use_cases.exams.get_student_attempts_uc import (
    GetStudentAttemptsUseCase,
)
from modules.assessment.application.use_cases.exams.leaderboard_use_case import (
    GetLeaderboardUseCase,
)
from modules.assessment.application.use_cases.exams.manage_focus_events_uc import (
    ClearAttemptFocusEventsUseCase,
    DeleteFocusEventUseCase,
)
from modules.assessment.application.use_cases.exams.stats_use_case import (
    GetExamStatsUseCase,
)
from modules.assessment.domain.events import AttemptViolationEvent
from modules.assessment.domain.interfaces import (
    IAttemptRepository,
    IExamQuestionRepository,
    IExamRepository,
    IFocusEventRepository,
)
from modules.assessment.infrastructure.repositories.attempts import AttemptRepository
from modules.assessment.infrastructure.repositories.exam_questions import (
    ExamQuestionRepository,
)
from modules.assessment.infrastructure.repositories.exams import ExamRepository
from modules.assessment.infrastructure.repositories.focus_events import (
    FocusEventRepository,
)
from modules.question_bank.domain.interfaces import (
    IAttemptRescorer,
    IQuestionAttemptReader,
)


class AssessmentProvider(Provider):
    """Dishka provider for the assessment (exams, attempts, leaderboard, stats) domain."""

    exam_repo = provide(ExamRepository, scope=Scope.REQUEST, provides=IExamRepository)
    exam_question_repo = provide(
        ExamQuestionRepository,
        scope=Scope.REQUEST,
        provides=IExamQuestionRepository,
    )
    attempt_repo = provide(
        AttemptRepository,
        scope=Scope.REQUEST,
        provides=IAttemptRepository,
    )
    question_attempt_reader = alias(
        source=IAttemptRepository,
        provides=IQuestionAttemptReader,
    )
    focus_event_repo = provide(
        FocusEventRepository,
        scope=Scope.REQUEST,
        provides=IFocusEventRepository,
    )

    create_exam_uc = provide(CreateExamUseCase, scope=Scope.REQUEST)
    delete_exam_uc = provide(DeleteExamUseCase, scope=Scope.REQUEST)
    get_exam_uc = provide(GetExamUseCase, scope=Scope.REQUEST)
    list_exam_questions_uc = provide(ListExamQuestionsUseCase, scope=Scope.REQUEST)
    list_exams_uc = provide(ListExamsUseCase, scope=Scope.REQUEST)
    set_exam_questions_uc = provide(SetExamQuestionsUseCase, scope=Scope.REQUEST)
    update_exam_uc = provide(UpdateExamUseCase, scope=Scope.REQUEST)
    get_exam_stats_uc = provide(GetExamStatsUseCase, scope=Scope.REQUEST)
    get_student_attempts_uc = provide(GetStudentAttemptsUseCase, scope=Scope.REQUEST)
    delete_exam_attempt_uc = provide(DeleteExamAttemptUseCase, scope=Scope.REQUEST)
    delete_focus_event_uc = provide(DeleteFocusEventUseCase, scope=Scope.REQUEST)
    clear_attempt_focus_events_uc = provide(
        ClearAttemptFocusEventsUseCase, scope=Scope.REQUEST
    )
    get_leaderboard_uc = provide(GetLeaderboardUseCase, scope=Scope.REQUEST)

    start_attempt_uc = provide(StartAttemptUseCase, scope=Scope.REQUEST)
    get_active_attempt_uc = provide(GetActiveAttemptUseCase, scope=Scope.REQUEST)
    submit_attempt_uc = provide(SubmitAttemptUseCase, scope=Scope.REQUEST)
    get_attempt_uc = provide(GetAttemptUseCase, scope=Scope.REQUEST)
    get_attempt_detail_uc = provide(GetAttemptDetailUseCase, scope=Scope.REQUEST)
    list_exam_attempts_uc = provide(ListExamAttemptsUseCase, scope=Scope.REQUEST)
    patch_attempt_answers_uc = provide(PatchAttemptAnswersUseCase, scope=Scope.REQUEST)
    list_user_attempts_uc = provide(ListUserAttemptsUseCase, scope=Scope.REQUEST)
    review_attempt_uc = provide(ReviewAttemptUseCase, scope=Scope.REQUEST)
    rescore_attempt_uc = provide(RescoreAttemptUseCase, scope=Scope.REQUEST)
    attempt_rescorer = alias(
        source=RescoreAttemptUseCase,
        provides=IAttemptRescorer,
    )

    @provide(scope=Scope.REQUEST)
    def record_focus_event_uc(
        self,
        attempt_repo: IAttemptRepository,
        focus_repo: IFocusEventRepository,
        bus: EventBus,
    ) -> RecordFocusEventUseCase:
        return RecordFocusEventUseCase(attempt_repo, focus_repo, bus)


async def register_assessment_event_handlers(container) -> None:
    """Register assessment domain event handlers on the shared EventBus."""
    bus = await container.get(EventBus)

    async def handle_violation(event: AttemptViolationEvent) -> None:
        async with container(scope=Scope.REQUEST) as request_container:
            submit_uc = await request_container.get(SubmitAttemptUseCase)
            handler = AttemptViolationHandler(submit_uc)
            await handler(event)

    bus.subscribe(AttemptViolationEvent, handle_violation)
