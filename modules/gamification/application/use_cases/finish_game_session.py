from uuid import UUID

from core.security import UserSource
from core.utils import ict_to_utc, now_ict
from modules.gamification.application.dtos.game import GameSessionOut
from modules.gamification.application.services.game_hydration import (
    GameHydrationService,
)
from modules.gamification.domain.interfaces import IGameSessionRepository
from modules.gamification.domain.value_objects import GameSessionStatus
from modules.gamification.infrastructure.adapters.game_leaderboard_cache import (
    GameLeaderboardCache,
)
from modules.homework.application.dtos.homework import GameSubmissionWebhookPayload
from modules.homework.infrastructure.adapters.manage_webhook import (
    dispatch_manage_submission_webhook,
)


class FinishGameSessionUseCase:
    def __init__(
        self,
        ps_repo: IGameSessionRepository,
        hydration: GameHydrationService,
        cache: GameLeaderboardCache | None = None,
    ) -> None:
        self._ps_repo = ps_repo
        self._hydration = hydration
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
            session.completed_at = now_ict()

            lesson_slug = session.lesson_slug or "unknown"
            count_completed = await self._ps_repo.count_completed_by_lesson(
                user_id, lesson_slug
            )
            session.gamification.finalize_score(count_completed)

            if self._cache:
                await self._cache.invalidate(lesson_slug)

            session = await self._ps_repo.save(session)

            state = session.gamification
            total_questions = len(session.question_sequence)
            answered_count = (
                min(state.last_question_index, total_questions)
                if total_questions > 0
                else state.last_question_index
            )
            remaining_lives = state.lives
            is_lost = remaining_lives <= 0
            is_completed = (
                total_questions > 0
                and answered_count >= total_questions
                and not is_lost
            )
            dispatch_manage_submission_webhook(
                GameSubmissionWebhookPayload(
                    lesson_slug=lesson_slug,
                    session_id=str(session.id),
                    user_id=user_id,
                    completed_at=ict_to_utc(session.completed_at or now_ict()),
                    is_completed=is_completed,
                    answered_count=answered_count,
                    total_questions=total_questions,
                    correct_count=state.correct_count,
                    is_game_over=is_lost,
                    remaining_lives=remaining_lives,
                    final_score=float(state.final_score),
                ),
                user_source=user_source,
            )

        return await self._hydration.to_session_out(
            session, include_current_question=False
        )
