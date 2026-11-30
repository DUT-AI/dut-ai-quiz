from uuid import uuid4

from modules.gamification.domain import (
    GameSessionEntity,
    GameSessionStatus,
    GamificationItem,
    GamificationState,
)


def test_gamification_state_defaults_and_session_entity() -> None:
    state = GamificationState()
    assert state.lives == 3
    assert state.gold == 0
    assert GamificationItem.TIME_FREEZE.value == "time_freeze"

    session = GameSessionEntity(
        id=uuid4(),
        user_id=7,
        lesson_slug="intro-python",
        status=GameSessionStatus.IN_PROGRESS,
        gamification=state,
    )
    assert session.status == GameSessionStatus.IN_PROGRESS
    assert session.gamification.lives == 3
