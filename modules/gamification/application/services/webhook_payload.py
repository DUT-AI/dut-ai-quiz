from core.integrations.manage_webhook import GameSubmissionWebhookPayload
from core.utils import ict_to_utc, now_utc
from modules.gamification.domain.entities import GameSessionEntity


def build_game_submission_webhook_payload(
    session: GameSessionEntity,
    user_id: int,
) -> GameSubmissionWebhookPayload:
    state = session.gamification
    lesson_slug = session.lesson_slug or "unknown"
    total_questions = len(session.question_sequence)
    answered_count = (
        min(state.last_question_index, total_questions)
        if total_questions > 0
        else state.last_question_index
    )
    remaining_lives = state.lives
    is_lost = remaining_lives <= 0
    is_completed = (
        total_questions > 0 and answered_count >= total_questions and not is_lost
    )
    return GameSubmissionWebhookPayload(
        lesson_slug=lesson_slug,
        session_id=str(session.id),
        user_id=user_id,
        completed_at=ict_to_utc(session.completed_at or now_utc()),
        is_completed=is_completed,
        answered_count=answered_count,
        total_questions=total_questions,
        correct_count=state.correct_count,
        is_game_over=is_lost,
        remaining_lives=remaining_lives,
        final_score=float(state.final_score),
    )
