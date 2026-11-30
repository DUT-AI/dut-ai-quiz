from datetime import datetime
from uuid import uuid4

from modules.hackathon.domain import (
    HackathonSubmissionEntity,
    HackathonTaskEntity,
    MetricType,
    SubmissionStatus,
)
from modules.hackathon.domain.services.hackathon_leaderboard import (
    HackathonLeaderboardDomainService,
)


def test_hackathon_leaderboard_ranks_by_metric_direction() -> None:
    task_acc = HackathonTaskEntity(
        id=uuid4(),
        hackathon_id=uuid4(),
        name="Classification",
        problem_description_md="# Classify",
        private_test_url="s3://bucket/priv.csv",
        public_test_url="s3://bucket/pub.csv",
        metric_type=MetricType.ACCURACY,
        max_submissions=5,
        created_at=datetime(2026, 1, 1),
    )
    sub_low = HackathonSubmissionEntity(
        id=uuid4(),
        task_id=task_acc.id,
        user_id=1,
        script_url="a.py",
        status=SubmissionStatus.PUBLISHED,
        public_score=0.75,
        created_at=datetime(2026, 1, 1, 10, 0, 0),
    )
    sub_high = HackathonSubmissionEntity(
        id=uuid4(),
        task_id=task_acc.id,
        user_id=2,
        script_url="b.py",
        status=SubmissionStatus.PUBLISHED,
        public_score=0.92,
        created_at=datetime(2026, 1, 1, 10, 5, 0),
    )

    svc = HackathonLeaderboardDomainService()
    ranked = svc.calculate_leaderboard(
        [task_acc], [sub_low, sub_high], is_private=False
    )
    assert [row.user_id for row in ranked] == [2, 1]
    assert ranked[0].task_scores[str(task_acc.id)] == 0.92
    assert ranked[0].total_score == 1.0
