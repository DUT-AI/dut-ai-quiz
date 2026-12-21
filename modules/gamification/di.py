from dishka import Provider, Scope, alias, provide
from redis.asyncio import Redis

from modules.gamification.application.services.game_hydration import (
    GameHydrationService,
)
from modules.gamification.application.services.game_items.microscope import (
    MicroscopeItemStrategy,
)
from modules.gamification.application.services.game_items.registry import (
    GameItemRegistry,
)
from modules.gamification.application.services.game_items.time_freeze import (
    TimeFreezeItemStrategy,
)
from modules.gamification.application.services.game_items.turn_buff import (
    TurnBuffItemStrategy,
)
from modules.gamification.application.use_cases import (
    FinishGameSessionUseCase,
    GetActiveGameSessionUseCase,
    GetGameHistorySummaryUseCase,
    GetGameLeaderboardUseCase,
    GetGameSessionReviewUseCase,
    GetGameSessionUseCase,
    GetUserMatchHistoryUseCase,
    ListGameHistoryUseCase,
    ListGameSessionsForSyncUseCase,
    PatchGameAnswerUseCase,
    StartGameSessionUseCase,
    UseItemGameUseCase,
)
from modules.gamification.domain.interfaces import (
    IGameLeaderboardCache,
    IGameSessionAnswerRepository,
    IGameSessionRepository,
)
from modules.gamification.domain.value_objects import GamificationItem
from modules.gamification.infrastructure.adapters.game_leaderboard_cache import (
    GameLeaderboardCache,
)
from modules.gamification.infrastructure.repositories.game_answers import (
    GameSessionAnswerRepository,
)
from modules.gamification.infrastructure.repositories.game_sessions import (
    GameSessionRepository,
)
from modules.question_bank.domain.interfaces import IQuestionRepository


class GamificationProvider(Provider):
    """Dishka provider for the gamification domain."""

    game_session_repo = provide(
        GameSessionRepository,
        scope=Scope.REQUEST,
        provides=IGameSessionRepository,
    )
    game_answer_repo = provide(
        GameSessionAnswerRepository,
        scope=Scope.REQUEST,
        provides=IGameSessionAnswerRepository,
    )

    @provide(scope=Scope.APP)
    def game_leaderboard_cache(self, redis: Redis) -> IGameLeaderboardCache:
        return GameLeaderboardCache(redis, ttl=600)

    game_leaderboard_cache_opt = alias(
        source=IGameLeaderboardCache,
        provides=IGameLeaderboardCache | None,
    )

    game_hydration_service = provide(GameHydrationService, scope=Scope.REQUEST)

    @provide(scope=Scope.REQUEST)
    def game_item_registry(
        self,
        question_repo: IQuestionRepository,
    ) -> GameItemRegistry:
        return GameItemRegistry(
            [
                MicroscopeItemStrategy(question_repo),
                TimeFreezeItemStrategy(),
                TurnBuffItemStrategy(GamificationItem.DOUBLE_POINTS),
                TurnBuffItemStrategy(GamificationItem.SHIELD),
            ]
        )

    start_game_session_uc = provide(StartGameSessionUseCase, scope=Scope.REQUEST)
    use_item_game_uc = provide(UseItemGameUseCase, scope=Scope.REQUEST)
    patch_game_answer_uc = provide(PatchGameAnswerUseCase, scope=Scope.REQUEST)
    get_game_session_uc = provide(GetGameSessionUseCase, scope=Scope.REQUEST)
    get_game_session_review_uc = provide(
        GetGameSessionReviewUseCase, scope=Scope.REQUEST
    )
    finish_game_session_uc = provide(FinishGameSessionUseCase, scope=Scope.REQUEST)
    get_active_game_session_uc = provide(
        GetActiveGameSessionUseCase, scope=Scope.REQUEST
    )
    list_game_history_uc = provide(ListGameHistoryUseCase, scope=Scope.REQUEST)
    get_game_history_summary_uc = provide(
        GetGameHistorySummaryUseCase, scope=Scope.REQUEST
    )
    get_game_leaderboard_uc = provide(GetGameLeaderboardUseCase, scope=Scope.REQUEST)
    get_user_match_history_uc = provide(GetUserMatchHistoryUseCase, scope=Scope.REQUEST)
    list_game_sessions_for_sync_uc = provide(
        ListGameSessionsForSyncUseCase, scope=Scope.REQUEST
    )
