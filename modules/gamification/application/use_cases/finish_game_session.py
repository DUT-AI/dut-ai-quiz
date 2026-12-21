from uuid import UUID

from core.database.uow import IUnitOfWork
from core.integrations.manage_webhook import dispatch_manage_submission_webhook
from core.security import UserSource
from core.utils import now_utc
from modules.gamification.application.dtos.game import GameSessionOut
from modules.gamification.application.services.game_hydration import (
    GameHydrationService,
)
from modules.gamification.application.services.webhook_payload import (
    build_game_submission_webhook_payload,
)
from modules.gamification.domain.interfaces import (
    IGameLeaderboardCache,
    IGameSessionRepository,
)
from modules.gamification.domain.value_objects import GameSessionStatus


class FinishGameSessionUseCase:
    def __init__(
        self,
        ps_repo: IGameSessionRepository,
        hydration: GameHydrationService,
        uow: IUnitOfWork,
        cache: IGameLeaderboardCache | None = None,
    ) -> None:
        self._ps_repo = ps_repo
        self._hydration = hydration
        self._uow = uow
        self._cache = cache

    async def execute(
        self,
        session_id: UUID,
        user_id: int,
        user_source: UserSource = UserSource.MANAGE,
    ) -> GameSessionOut | None:
        session = await self._ps_repo.get(session_id)
        if not session or session.user_id != user_id:
            return None

        if session.status != GameSessionStatus.COMPLETED:
            session.status = GameSessionStatus.COMPLETED
            session.completed_at = now_utc()

            lesson_slug = session.lesson_slug or "unknown"
            count_completed = await self._ps_repo.count_completed_by_lesson(
                user_id, lesson_slug
            )
            session.gamification.finalize_score(count_completed)

            session = await self._ps_repo.save(session)
            await self._uow.commit()

            if self._cache:
                await self._cache.invalidate(lesson_slug)

            dispatch_manage_submission_webhook(
                build_game_submission_webhook_payload(session, user_id),
                user_source=user_source,
            )

        return await self._hydration.to_session_out(
            session, include_current_question=False
        )
