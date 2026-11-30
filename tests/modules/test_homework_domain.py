from datetime import datetime, timedelta
from uuid import uuid4

from modules.homework.domain import (
    HomeworkEntity,
    HomeworkRubric,
    HomeworkSubmissionStatus,
    HomeworkWorkerUnavailableException,
)
from modules.homework.domain.fingerprints import build_fingerprint, find_plagiarism
from modules.homework.domain.models import SourceFile, StoredFingerprint
from modules.homework.domain.retry import GradingAttempt, GradingRetryPolicy


def test_homework_rubric_normalizes_title_and_description() -> None:
    rubric = HomeworkRubric.model_validate(
        {
            "title": "Binary Search",
            "description": "Implement iterative binary search",
            "criteria": [
                {
                    "id": "correctness",
                    "criterion": "Correctness",
                    "description": "Passes edge cases",
                    "weight": 5.0,
                }
            ],
        }
    )
    assert rubric.topic == "Binary Search"
    assert rubric.objective == "Implement iterative binary search"


def test_homework_fingerprints_and_retry_policy() -> None:
    code = (
        "def binary_search(arr, target):\n"
        "    lo, hi = 0, len(arr) - 1\n"
        "    while lo <= hi:\n"
        "        mid = (lo + hi) // 2\n"
        "        if arr[mid] == target:\n"
        "            return mid\n"
        "        if arr[mid] < target:\n"
        "            lo = mid + 1\n"
        "        else:\n"
        "            hi = mid - 1\n"
        "    return -1\n"
    )
    fp = build_fingerprint(SourceFile(name="main.py", content=code))
    assert fp["file_name"] == "main.py"
    assert fp["fingerprints"]
    stored = StoredFingerprint(
        user_id=9,
        file_name="main.py",
        fingerprints=frozenset(fp["fingerprints"]),
    )
    _, overall_sim, copied_user = find_plagiarism([fp], [stored])
    assert overall_sim == 1.0
    assert copied_user == 9

    policy = GradingRetryPolicy(max_attempts=3, lease_duration=timedelta(seconds=120))
    now = datetime(2026, 1, 1)
    assert policy.can_retry(GradingAttempt(1, now), retryable=True) is True
    assert policy.can_retry(GradingAttempt(3, now), retryable=True) is False
    assert HomeworkSubmissionStatus.GRADING.value == "GRADING"
    assert HomeworkWorkerUnavailableException().status_code == 503
    hw = HomeworkEntity(
        lesson_id=uuid4(), title="HW1", description="Desc", created_by=1
    )
    assert hw.grading_status == "PENDING"
