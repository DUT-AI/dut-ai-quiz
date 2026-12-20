from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from core.utils import ict_to_utc
from modules.gamification.application.dtos.game import GameSessionSyncOutDTO
from modules.gamification.infrastructure.repositories.game_sessions import (
    GameSessionRepository,
)


def test_ict_to_utc_converts_naive_ict_to_aware_utc():
    naive_ict = datetime(2026, 12, 20, 17, 30, 0)
    converted = ict_to_utc(naive_ict)
    assert converted == datetime(2026, 12, 20, 10, 30, 0, tzinfo=UTC)


@pytest.mark.asyncio
async def test_game_sessions_for_sync_returns_raw_win_and_game_over_fields():
    won_session = SimpleNamespace(
        id=uuid4(),
        user_id=101,
        completed_at=datetime(2026, 12, 20, 17, 0, 0),  # naive ICT
        final_score=120.0,
        question_limit=5,
        question_sequence=[{"id": f"q{i}"} for i in range(5)],
        gamification_state={
            "lives": 2,
            "last_question_index": 5,
            "correct_count": 4,
        },
    )
    lost_session = SimpleNamespace(
        id=uuid4(),
        user_id=102,
        completed_at=datetime(2026, 12, 20, 18, 0, 0),  # naive ICT
        final_score=30.0,
        question_limit=5,
        question_sequence=[{"id": f"q{i}"} for i in range(5)],
        gamification_state={
            "lives": 0,
            "last_question_index": 3,
            "correct_count": 1,
        },
    )

    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [won_session, lost_session]
    mock_result = MagicMock()
    mock_result.scalars.return_value = mock_scalars
    session = AsyncMock()
    session.execute.return_value = mock_result

    repo = GameSessionRepository(session)
    rows = await repo.list_completed_sessions_for_sync("lesson-1")

    dtos = [GameSessionSyncOutDTO(**row) for row in rows]
    assert len(dtos) == 2

    won = dtos[0]
    assert won.user_id == 101
    assert won.is_completed is True
    assert won.is_game_over is False
    assert won.remaining_lives == 2
    assert won.answered_count == 5
    assert won.total_questions == 5
    assert won.correct_count == 4
    assert won.final_score == 120.0
    assert won.completed_at == datetime(2026, 12, 20, 10, 0, 0, tzinfo=UTC)

    lost = dtos[1]
    assert lost.user_id == 102
    assert lost.is_completed is False
    assert lost.is_game_over is True
    assert lost.remaining_lives == 0
    assert lost.answered_count == 3
    assert lost.total_questions == 5
    assert lost.correct_count == 1
    assert lost.final_score == 30.0
    assert lost.completed_at == datetime(2026, 12, 20, 11, 0, 0, tzinfo=UTC)
