from datetime import datetime, timedelta
from uuid import uuid4

from modules.assessment.application.services.scoring import score_attempt
from modules.assessment.domain.entities import ExamEntity
from modules.assessment.domain.exceptions import (
    ExamEndedException,
    ExamNotStartedException,
    MaxAttemptsReachedException,
)
from modules.assessment.domain.value_objects import AttemptStatus, ShuffledSnapshot
from modules.question_bank.domain.entities import (
    Difficulty,
    PoolType,
    QuestionEntity,
    QuestionOptionEntity,
)


def test_score_attempt_calculates_exact_ratio() -> None:
    now = datetime(2026, 1, 1)
    q1 = QuestionEntity(
        id=uuid4(),
        pool_type=PoolType.EXAM,
        difficulty=Difficulty.EASY,
        content="Q1",
        options=[
            QuestionOptionEntity(id="a", text="A", is_correct=True),
            QuestionOptionEntity(id="b", text="B", is_correct=False),
        ],
        solution=None,
        lesson_id=None,
        tags=[],
        created_by=1,
        created_at=now,
    )
    q2 = QuestionEntity(
        id=uuid4(),
        pool_type=PoolType.EXAM,
        difficulty=Difficulty.MEDIUM,
        content="Q2",
        options=[
            QuestionOptionEntity(id="c", text="C", is_correct=False),
            QuestionOptionEntity(id="d", text="D", is_correct=True),
        ],
        solution=None,
        lesson_id=None,
        tags=[],
        created_by=1,
        created_at=now,
    )
    score = score_attempt([q1, q2], {q1.id: "a", q2.id: "c"})
    assert score == 5.0


def test_shuffled_snapshot_and_exam_timing_exceptions() -> None:
    snap = ShuffledSnapshot(question_order=["q1", "q2"], options={"q1": ["b", "a"]})
    assert snap.question_order == ["q1", "q2"]
    assert AttemptStatus.COMPLETED.value == "COMPLETED"
    assert ExamNotStartedException().status_code == 403
    assert ExamEndedException().status_code == 403
    assert MaxAttemptsReachedException().status_code == 403
    exam = ExamEntity(
        id=uuid4(),
        title="Midterm",
        description="",
        start_time=None,
        end_time=None,
        duration_minutes=45,
        max_attempts=1,
        is_published=True,
        created_by=1,
        participant_ids=[],
    )
    assert exam.duration_minutes == 45
    assert timedelta(minutes=exam.duration_minutes).total_seconds() == 2700
