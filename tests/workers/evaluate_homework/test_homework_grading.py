import gzip
import io
import json
import tarfile
import zipfile
from dataclasses import replace
from datetime import datetime
from typing import Any
from uuid import uuid4

import py7zr
import pytest

from apps.worker.evaluate_homework.arq_tasks import evaluate_homework_job
from modules.homework.application.use_cases import (
    EvaluateHomeworkSubmissionUseCase,
    RegisterHomeworkUseCase,
)
from modules.homework.domain import (
    GradeResult,
    GradingCriterion,
    HomeworkGradingRecord,
    HomeworkRubric,
    InvalidArtifactError,
    SourceFile,
    SubmissionGradingRecord,
)
from modules.homework.domain.fingerprints import (
    build_fingerprint,
    find_plagiarism,
)
from modules.homework.domain.retry import GradingAttempt
from modules.homework.infrastructure.adapters.archive_reader import (
    S3HomeworkArtifactReader,
)
from modules.homework.infrastructure.adapters.arq_homework_queue import (
    ArqHomeworkGradingQueue,
)
from modules.homework.infrastructure.adapters.gemini_grading_engine import (
    _analyze_sources,
)


class RepositoryStub:
    def __init__(
        self,
        homework: HomeworkGradingRecord,
        submission: SubmissionGradingRecord | None = None,
    ) -> None:
        self.homework = homework
        self.submission = submission
        self.saved_result = None
        self.saved_plagiarism = None
        self.saved_fingerprints = []
        self.saved_error = None

    async def get_homework(self, homework_id):
        return self.homework if homework_id == self.homework.id else None

    async def claim_homework(self, homework_id):
        return GradingAttempt(1, datetime(2026, 10, 11))

    async def save_homework_rubric(self, homework_id, rubric, *, attempt):
        self.homework = replace(self.homework, grading_rubric=rubric)
        return True

    async def save_homework_error(
        self, homework_id, error, *, attempt, retryable=False
    ):
        return True

    async def get_submission(self, submission_id):
        if self.submission and submission_id == self.submission.id:
            return self.submission
        return None

    async def claim_submission(self, submission_id):
        return GradingAttempt(1, datetime(2026, 10, 11))

    async def save_submission_result(
        self,
        submission_id,
        result,
        plagiarism,
        copied_user_id,
        *,
        attempt,
        fingerprints,
    ):
        self.saved_result = result
        self.saved_plagiarism = plagiarism
        self.saved_fingerprints = fingerprints
        return True

    async def save_submission_error(
        self,
        submission_id,
        error,
        *,
        attempt,
        final,
        retryable=False,
    ):
        self.saved_error = (submission_id, error, final)
        return True

    async def list_previous_fingerprints(
        self,
        homework_id,
        user_id,
        file_names,
    ):
        return []


class ArtifactReaderStub:
    async def read_homework_text(self, object_key):
        return "Write main.py"

    async def read_submission_sources(self, object_key):
        return [SourceFile(name="main.py", content="print('ok')")]


class GradingEngineStub:
    def __init__(self, score: float = 9.0, is_pass: bool = True) -> None:
        self.score = score
        self.is_pass = is_pass

    async def create_rubric(self, homework, attachment_text):
        return HomeworkRubric(
            topic="Python",
            required_files=["main.py"],
            requirements=["Print ok"],
            criteria=[
                GradingCriterion(
                    id="print_output",
                    criterion="Kết quả đầu ra",
                    description="In đúng giá trị mà đề bài yêu cầu.",
                    weight=7,
                ),
                GradingCriterion(
                    id="required_file",
                    criterion="Cấu trúc bài nộp",
                    description="Có đầy đủ file Python bắt buộc.",
                    weight=2,
                ),
                GradingCriterion(
                    id="code_quality",
                    criterion="Chất lượng mã nguồn",
                    description="Mã nguồn rõ ràng và dễ đọc.",
                    weight=1,
                ),
            ],
        )

    async def grade(self, rubric, sources):
        return GradeResult(
            is_pass=self.is_pass,
            score=self.score,
            feedback="Good",
            score_details=[],
        )


class InvalidArtifactReaderStub(ArtifactReaderStub):
    async def read_submission_sources(self, object_key):
        raise InvalidArtifactError("Archive bị hỏng")


class InvalidEvaluationUseCaseStub:
    async def execute(self, submission_id):
        raise InvalidArtifactError("Bài nộp không hợp lệ")


@pytest.mark.asyncio
async def test_submission_is_graded_without_external_checker(retry_policy) -> None:
    homework_id = uuid4()
    submission_id = uuid4()
    repository = RepositoryStub(
        HomeworkGradingRecord(
            id=homework_id,
            title="Python",
            description="Write main.py",
            attachment_key=None,
            grading_rubric=None,
        ),
        SubmissionGradingRecord(
            id=submission_id,
            homework_id=homework_id,
            user_id=99,
            object_key="submission.zip",
            status="GRADING",
            score=None,
        ),
    )
    reader = ArtifactReaderStub()
    engine = GradingEngineStub()
    register = RegisterHomeworkUseCase(repository, reader, engine, retry_policy)
    evaluate = EvaluateHomeworkSubmissionUseCase(
        repository,
        reader,
        engine,
        register,
        0.8,
        retry_policy,
        notifier=NotifierStub(),
    )

    score = await evaluate.execute(submission_id)

    assert score == 9.0
    assert repository.saved_result.is_pass is True
    assert repository.homework.grading_rubric is not None
    assert repository.saved_fingerprints[0]["file_name"] == "main.py"


@pytest.mark.asyncio
async def test_invalid_archive_is_marked_as_final_failure(retry_policy) -> None:
    homework_id = uuid4()
    submission_id = uuid4()
    repository = RepositoryStub(
        HomeworkGradingRecord(
            id=homework_id,
            title="Python",
            description="Write main.py",
            attachment_key=None,
            grading_rubric=HomeworkRubric(topic="Python").model_dump(),
        ),
        SubmissionGradingRecord(
            id=submission_id,
            homework_id=homework_id,
            user_id=99,
            object_key="submission.rar",
            status="GRADING",
            score=None,
        ),
    )
    reader = InvalidArtifactReaderStub()
    engine = GradingEngineStub()
    register = RegisterHomeworkUseCase(repository, reader, engine, retry_policy)
    evaluate = EvaluateHomeworkSubmissionUseCase(
        repository,
        reader,
        engine,
        register,
        0.8,
        retry_policy,
        notifier=NotifierStub(),
    )

    with pytest.raises(InvalidArtifactError, match="Archive bị hỏng"):
        await evaluate.execute(submission_id)

    assert repository.saved_error == (
        submission_id,
        "Archive bị hỏng",
        True,
    )


@pytest.mark.asyncio
async def test_invalid_submission_does_not_retry_arq_job() -> None:
    submission_id = uuid4()

    await evaluate_homework_job(
        {"evaluate_use_case": InvalidEvaluationUseCaseStub(), "job_try": 1},
        str(submission_id),
    )


def test_identical_python_sources_are_detected() -> None:
    current = build_fingerprint(
        SourceFile(name="main.py", content="def add(a, b): return a + b")
    )
    previous = [
        type(
            "Stored",
            (),
            {
                "user_id": 7,
                "file_name": "main.py",
                "fingerprints": frozenset(current["fingerprints"]),
            },
        )()
    ]

    _, score, user_id = find_plagiarism([current], previous)

    assert score == 1.0
    assert user_id == 7


def test_plagiarism_score_covers_the_whole_multifile_submission() -> None:
    copied = build_fingerprint(
        SourceFile(name="main.py", content="print('shared bootstrap')")
    )
    original = build_fingerprint(
        SourceFile(
            name="model.py",
            content=(
                "class Model:\n"
                "    def train(self, values):\n"
                "        return [value * 3 for value in values]\n"
            ),
        )
    )
    previous = [
        type(
            "Stored",
            (),
            {
                "user_id": 7,
                "file_name": "main.py",
                "fingerprints": frozenset(copied["fingerprints"]),
            },
        )()
    ]

    _, score, user_id = find_plagiarism([copied, original], previous)

    assert 0 < score < 0.8
    assert user_id == 7


def test_static_analysis_enforces_allowed_library_policy() -> None:
    result = _analyze_sources(
        HomeworkRubric(
            topic="ML",
            allowed_libraries=["pytorch"],
        ),
        [
            SourceFile(
                name="main.py",
                content="import os\nimport torch\nimport pandas\n",
            )
        ],
    )

    assert result["unauthorized_imports"] == ["pandas"]
    assert result["forbidden_imports"] == []


def test_static_analysis_maps_forbidden_library_names() -> None:
    result = _analyze_sources(
        HomeworkRubric(
            topic="ML",
            forbidden_libraries=["pytorch"],
        ),
        [SourceFile(name="main.py", content="import torchvision\n")],
    )

    assert result["forbidden_imports"] == ["torchvision"]


def test_static_analysis_allows_modules_from_the_submitted_project() -> None:
    result = _analyze_sources(
        HomeworkRubric(
            topic="Project",
            allowed_libraries=["requests"],
        ),
        [
            SourceFile(
                name="main.py",
                content="from project import helpers\nimport requests\n",
            ),
            SourceFile(
                name="project/helpers.py",
                content="def answer():\n    return 42\n",
            ),
        ],
    )

    assert result["unauthorized_imports"] == []
    assert result["local_modules"] == ["helpers", "main", "project"]


def test_zip_source_reader_extracts_python_only() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("src/main.py", "print('ok')")
        archive.writestr("README.md", "ignored")

    sources = S3HomeworkArtifactReader._read_python_sources(
        buffer.getvalue(),
        "submission.zip",
    )

    assert sources == [SourceFile(name="src/main.py", content="print('ok')")]


def test_zip_source_reader_extracts_all_gradable_notebook_content() -> None:
    notebook = {
        "cells": [
            {
                "cell_type": "markdown",
                "source": ["## Câu trả lời lý thuyết\n", "Độ phức tạp là O(n)."],
            },
            {
                "cell_type": "code",
                "source": ["def answer():\n", "    return 42\n"],
            },
            {
                "cell_type": "code",
                "source": "print(answer())",
                "outputs": [
                    {"output_type": "stream", "name": "stdout", "text": "42\n"},
                    {
                        "output_type": "execute_result",
                        "data": {"text/plain": ["Result: 42"]},
                        "execution_count": 2,
                    },
                ],
            },
        ],
        "metadata": {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("submission.ipynb", json.dumps(notebook))

    sources = S3HomeworkArtifactReader._read_python_sources(
        buffer.getvalue(),
        "submission.zip",
    )

    assert sources == [
        SourceFile(
            name="submission.ipynb",
            content=(
                "# --- markdown cell 1 ---\n"
                "# ## Câu trả lời lý thuyết\n"
                "# Độ phức tạp là O(n).\n\n"
                "# --- code cell 2 ---\n"
                "def answer():\n"
                "    return 42\n\n"
                "# --- code cell 3 ---\n"
                "print(answer())\n\n"
                "# --- output 3.1 ---\n"
                "# 42\n\n"
                "# --- output 3.2 ---\n"
                "# Result: 42\n"
            ),
        )
    ]


def test_zip_source_reader_strips_embedded_base64_images() -> None:
    notebook = {
        "cells": [
            {
                "cell_type": "markdown",
                "source": [
                    "## Báo cáo\n",
                    "![screenshot](data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==)\n",
                    "Hình ảnh minh họa kết quả.",
                ],
            },
            {
                "cell_type": "code",
                "source": "print('done')",
                "outputs": [
                    {
                        "output_type": "display_data",
                        "data": {
                            "text/html": [
                                '<img src="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQEASABIAAD" />'
                            ]
                        },
                    }
                ],
            },
        ],
        "metadata": {},
        "nbformat": 4,
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("submission.ipynb", json.dumps(notebook))

    sources = S3HomeworkArtifactReader._read_python_sources(
        buffer.getvalue(),
        "submission.zip",
    )

    assert len(sources) == 1
    content = sources[0].content
    assert "data:image/" not in content
    assert "[image: base64 omitted]" in content
    assert "## Báo cáo" in content
    assert "Hình ảnh minh họa kết quả." in content


def test_markdown_only_notebook_is_accepted_for_theory_answers() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "submission.ipynb",
            json.dumps(
                {
                    "cells": [{"cell_type": "markdown", "source": "# Empty"}],
                    "nbformat": 4,
                }
            ),
        )

    sources = S3HomeworkArtifactReader._read_python_sources(
        buffer.getvalue(),
        "submission.zip",
    )

    assert sources == [
        SourceFile(
            name="submission.ipynb",
            content="# --- markdown cell 1 ---\n# # Empty\n",
        )
    ]


def test_homework_zip_allows_any_files_and_collects_every_pdf() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("README.md", "instructions")
        archive.writestr("assets/data.csv", "a,b")
        archive.writestr("part-2.pdf", b"second pdf")
        archive.writestr("part-1.PDF", b"first pdf")

    pdfs = S3HomeworkArtifactReader._read_pdfs_from_zip(buffer.getvalue())

    assert pdfs == [
        ("part-1.PDF", b"first pdf"),
        ("part-2.pdf", b"second pdf"),
    ]


def test_homework_zip_without_pdf_is_valid() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("requirements.md", "Use Python")

    assert S3HomeworkArtifactReader._read_pdfs_from_zip(buffer.getvalue()) == []


def test_notebook_shell_escape_is_not_a_python_syntax_error() -> None:
    notebook = {
        "cells": [
            {
                "cell_type": "code",
                "source": [
                    "!pip install pandas\n",
                    "%matplotlib inline\n",
                    "import pandas as pd\n",
                    "values = pd.Series([1, 2, 3])\n",
                ],
            }
        ],
        "nbformat": 4,
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("analysis.ipynb", json.dumps(notebook))

    sources = S3HomeworkArtifactReader._read_python_sources(
        buffer.getvalue(),
        "submission.zip",
    )
    analysis = _analyze_sources(HomeworkRubric(topic="Notebook"), sources)

    assert analysis["syntax_errors"] == []
    assert "Jupyter command ignored: !pip install pandas" in sources[0].content
    assert "Jupyter command ignored: %matplotlib inline" in sources[0].content


def test_shell_escape_in_python_file_remains_a_syntax_error() -> None:
    analysis = _analyze_sources(
        HomeworkRubric(topic="Python"),
        [SourceFile(name="main.py", content="!pip install pandas\nimport pandas")],
    )

    assert analysis["syntax_errors"]


def test_tar_gz_source_reader_extracts_python() -> None:
    buffer = io.BytesIO()
    content = b"def answer():\n    return 42\n"
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        info = tarfile.TarInfo("project/main.py")
        info.size = len(content)
        archive.addfile(info, io.BytesIO(content))

    sources = S3HomeworkArtifactReader._read_python_sources(
        buffer.getvalue(),
        "submission.tar.gz",
    )

    assert sources == [
        SourceFile(
            name="project/main.py",
            content="def answer():\n    return 42\n",
        )
    ]


def test_gzip_source_reader_extracts_single_python_file() -> None:
    sources = S3HomeworkArtifactReader._read_python_sources(
        gzip.compress(b"print('gzip')"),
        "main.py.gz",
    )

    assert sources == [SourceFile(name="main.py", content="print('gzip')")]


def test_7z_source_reader_extracts_python() -> None:
    buffer = io.BytesIO()
    with py7zr.SevenZipFile(buffer, mode="w") as archive:
        archive.writestr("print('7z')", "src/main.py")
        archive.writestr("ignored", "README.md")

    sources = S3HomeworkArtifactReader._read_python_sources(
        buffer.getvalue(),
        "submission.7z",
    )

    assert sources == [SourceFile(name="src/main.py", content="print('7z')")]


def test_archive_reader_rejects_unsafe_paths() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("../main.py", "print('unsafe')")

    with pytest.raises(ValueError, match="không an toàn"):
        S3HomeworkArtifactReader._read_python_sources(
            buffer.getvalue(),
            "submission.zip",
        )


def test_rar_extension_is_dispatched(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expected = [SourceFile(name="main.py", content="print('rar')")]
    monkeypatch.setattr(
        "modules.homework.infrastructure.adapters.archive_reader._read_rar_sources",
        lambda content: expected,
    )

    sources = S3HomeworkArtifactReader._read_python_sources(
        b"rar",
        "submission.rar",
    )

    assert sources == expected


@pytest.mark.asyncio
async def test_openai_llm_client_and_grading_engine() -> None:
    from unittest.mock import AsyncMock, MagicMock

    from modules.homework.infrastructure.adapters.gemini_grading_engine import (
        HomeworkGradingEngine,
    )
    from modules.homework.infrastructure.adapters.llm_clients import (
        OpenAILLMClient,
        _extract_json,
    )

    # Test _extract_json helper
    assert _extract_json('```json\n{"status": true}\n```') == '{"status": true}'
    assert _extract_json('Result is: {"status": true} done') == '{"status": true}'

    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()

    rubric_payload = {
        "topic": "Bài 1: Linear Regression",
        "objective": "Cài đặt thuật toán hồi quy",
        "notes": [],
        "required_files": ["main.py"],
        "allowed_libraries": [],
        "forbidden_libraries": [],
        "requirements": ["Viết hàm fit và predict"],
        "criteria": [
            {
                "id": "c1",
                "criterion": "Hàm fit",
                "description": "Huấn luyện mô hình",
                "weight": 5.0,
            },
            {
                "id": "c2",
                "criterion": "Hàm predict",
                "description": "Dự đoán",
                "weight": 5.0,
            },
        ],
    }

    mock_response.json.return_value = {
        "choices": [
            {"message": {"content": f"```json\n{json.dumps(rubric_payload)}\n```"}}
        ]
    }
    mock_client.post = AsyncMock(return_value=mock_response)

    llm_client = OpenAILLMClient(
        api_url="https://llm2.dutai.site/v1",
        model="ggml-org/gemma-4-e4b-it-GGUF:Q4_0",
        http_client=mock_client,
    )
    # Native token endpoints are covered separately with an HTTP MockTransport.
    llm_client.count_tokens = AsyncMock(return_value=100)
    engine = HomeworkGradingEngine(llm_client=llm_client)

    rubric = await engine.create_rubric(
        HomeworkGradingRecord(
            id=uuid4(),
            title="Linear Regression",
            description="Cài đặt hồi quy",
            attachment_key=None,
            grading_rubric=None,
        ),
        "Đề bài chi tiết...",
    )

    assert rubric.topic == "Bài 1: Linear Regression"
    assert rubric.title == "Bài 1: Linear Regression"
    assert rubric.objective == "Cài đặt thuật toán hồi quy"
    assert len(rubric.criteria) == 2
    assert sum(c.weight for c in rubric.criteria) == 10.0

    # Test grading
    grade_payload = {
        "evaluations": [
            {
                "id": "c1",
                "status": True,
                "description": "Đã cài đặt hàm fit chính xác",
            },
            {
                "id": "c2",
                "status": True,
                "description": "Đã cài đặt hàm predict chính xác",
            },
        ]
    }
    mock_response.json.return_value = {
        "choices": [{"message": {"content": json.dumps(grade_payload)}}]
    }

    grade_result = await engine.grade(
        rubric,
        [SourceFile(name="main.py", content="def fit(): pass\ndef predict(): pass")],
    )

    assert grade_result.is_pass is True
    assert grade_result.score == 10.0
    assert len(grade_result.score_details) == 2


@pytest.mark.asyncio
async def test_retry_stale_homework_use_case() -> None:
    from unittest.mock import AsyncMock, MagicMock
    from uuid import uuid4

    from modules.homework.application.use_cases import RetryStaleHomeworkUseCase

    hw_id1 = uuid4()
    hw_id2 = uuid4()
    sub_id1 = uuid4()
    sub_id2 = uuid4()

    mock_repo = MagicMock()
    mock_repo.list_stale_homework_ids = AsyncMock(return_value=[hw_id1, hw_id2])
    mock_repo.list_stale_submission_ids = AsyncMock(return_value=[sub_id1, sub_id2])

    mock_redis = MagicMock()
    mock_redis.enqueue_job = AsyncMock()

    use_case = RetryStaleHomeworkUseCase(
        repository=mock_repo,
        queue=ArqHomeworkGradingQueue(mock_redis, "test_queue"),
        stale_homework_minutes=10,
        stale_submission_minutes=15,
        days_limit=7,
        homework_batch_limit=10,
        submission_batch_limit=20,
    )

    result = await use_case.execute()

    assert result == {"homeworks_enqueued": 2, "submissions_enqueued": 2}
    assert mock_redis.enqueue_job.await_count == 4

    # Kiểm tra gọi register_homework_job
    mock_redis.enqueue_job.assert_any_await(
        "register_homework_job",
        homework_id=str(hw_id1),
        _queue_name="test_queue",
        _job_id=f"homework-register:{hw_id1}",
        _defer_by=1,
    )
    mock_redis.enqueue_job.assert_any_await(
        "register_homework_job",
        homework_id=str(hw_id2),
        _queue_name="test_queue",
        _job_id=f"homework-register:{hw_id2}",
        _defer_by=1,
    )

    # Kiểm tra gọi evaluate_homework_job
    mock_redis.enqueue_job.assert_any_await(
        "evaluate_homework_job",
        submission_id=str(sub_id1),
        _queue_name="test_queue",
        _job_id=f"homework-evaluate:{sub_id1}",
        _defer_by=1,
    )
    mock_redis.enqueue_job.assert_any_await(
        "evaluate_homework_job",
        submission_id=str(sub_id2),
        _queue_name="test_queue",
        _job_id=f"homework-evaluate:{sub_id2}",
        _defer_by=1,
    )


@pytest.mark.asyncio
async def test_retry_stale_homework_use_case_empty() -> None:
    from unittest.mock import AsyncMock, MagicMock

    from modules.homework.application.use_cases import RetryStaleHomeworkUseCase

    mock_repo = MagicMock()
    mock_repo.list_stale_homework_ids = AsyncMock(return_value=[])
    mock_repo.list_stale_submission_ids = AsyncMock(return_value=[])

    mock_redis = MagicMock()
    mock_redis.enqueue_job = AsyncMock()

    use_case = RetryStaleHomeworkUseCase(
        repository=mock_repo,
        queue=ArqHomeworkGradingQueue(mock_redis, "test_queue"),
    )

    result = await use_case.execute()
    assert result == {"homeworks_enqueued": 0, "submissions_enqueued": 0}
    mock_redis.enqueue_job.assert_not_called()


class NotifierStub:
    def __init__(self) -> None:
        self.graded_calls: list[tuple[Any, Any, Any]] = []
        self.failed_calls: list[tuple[Any, Any, str]] = []

    async def notify_graded(self, submission, homework, result):
        self.graded_calls.append((submission, homework, result))

    async def notify_failed(self, submission, homework, error):
        self.failed_calls.append((submission, homework, error))


@pytest.mark.asyncio
async def test_evaluate_submission_notifies_passing_grade(retry_policy) -> None:
    homework_id = uuid4()
    submission_id = uuid4()
    repository = RepositoryStub(
        HomeworkGradingRecord(
            id=homework_id,
            title="Python",
            description="Write main.py",
            attachment_key=None,
            grading_rubric=HomeworkRubric(topic="Python").model_dump(),
            lesson_id=uuid4(),
            lesson_slug="lesson-1",
        ),
        SubmissionGradingRecord(
            id=submission_id,
            homework_id=homework_id,
            user_id=99,
            object_key="submission.zip",
            status="GRADING",
            score=None,
        ),
    )
    reader = ArtifactReaderStub()
    engine = GradingEngineStub(score=9.0, is_pass=True)
    register = RegisterHomeworkUseCase(repository, reader, engine, retry_policy)
    notifier = NotifierStub()
    evaluate = EvaluateHomeworkSubmissionUseCase(
        repository,
        reader,
        engine,
        register,
        0.8,
        retry_policy,
        notifier=notifier,
    )

    score = await evaluate.execute(submission_id)

    assert score == 9.0
    assert len(notifier.graded_calls) == 1
    sub, hw, res = notifier.graded_calls[0]
    assert sub.id == submission_id
    assert hw.id == homework_id
    assert res.score == 9.0
    assert res.is_pass is True


@pytest.mark.asyncio
async def test_evaluate_submission_notifies_failing_grade(retry_policy) -> None:
    homework_id = uuid4()
    submission_id = uuid4()
    repository = RepositoryStub(
        HomeworkGradingRecord(
            id=homework_id,
            title="Python",
            description="Write main.py",
            attachment_key=None,
            grading_rubric=HomeworkRubric(topic="Python").model_dump(),
            lesson_id=uuid4(),
            lesson_slug="lesson-1",
        ),
        SubmissionGradingRecord(
            id=submission_id,
            homework_id=homework_id,
            user_id=99,
            object_key="submission.zip",
            status="GRADING",
            score=None,
        ),
    )
    reader = ArtifactReaderStub()
    engine = GradingEngineStub(score=5.0, is_pass=False)
    register = RegisterHomeworkUseCase(repository, reader, engine, retry_policy)
    notifier = NotifierStub()
    evaluate = EvaluateHomeworkSubmissionUseCase(
        repository,
        reader,
        engine,
        register,
        0.8,
        retry_policy,
        notifier=notifier,
    )

    score = await evaluate.execute(submission_id)

    assert score == 5.0
    assert len(notifier.graded_calls) == 1
    sub, hw, res = notifier.graded_calls[0]
    assert sub.id == submission_id
    assert hw.id == homework_id
    assert res.score == 5.0
    assert res.is_pass is False


@pytest.mark.asyncio
async def test_evaluate_submission_notifies_final_failure(retry_policy) -> None:
    homework_id = uuid4()
    submission_id = uuid4()
    repository = RepositoryStub(
        HomeworkGradingRecord(
            id=homework_id,
            title="Python",
            description="Write main.py",
            attachment_key=None,
            grading_rubric=HomeworkRubric(topic="Python").model_dump(),
            lesson_id=uuid4(),
            lesson_slug="lesson-1",
        ),
        SubmissionGradingRecord(
            id=submission_id,
            homework_id=homework_id,
            user_id=99,
            object_key="submission.rar",
            status="GRADING",
            score=None,
        ),
    )
    reader = InvalidArtifactReaderStub()
    engine = GradingEngineStub()
    register = RegisterHomeworkUseCase(repository, reader, engine, retry_policy)
    notifier = NotifierStub()
    evaluate = EvaluateHomeworkSubmissionUseCase(
        repository,
        reader,
        engine,
        register,
        0.8,
        retry_policy,
        notifier=notifier,
    )

    with pytest.raises(InvalidArtifactError):
        await evaluate.execute(submission_id)

    assert len(notifier.failed_calls) == 1
    sub, hw, err = notifier.failed_calls[0]
    assert sub.id == submission_id
    assert hw.id == homework_id
    assert "Archive bị hỏng" in err


@pytest.mark.asyncio
async def test_manage_notifier_dispatches_raw_coding_webhook() -> None:
    from datetime import UTC
    from unittest.mock import AsyncMock, patch

    from modules.homework.application.dtos.homework import (
        CodingSubmissionWebhookPayload,
    )
    from modules.homework.infrastructure.adapters.manage_notifier import (
        ManageHomeworkSubmissionNotifier,
    )

    notifier = ManageHomeworkSubmissionNotifier()
    sub = SubmissionGradingRecord(
        id=uuid4(),
        homework_id=uuid4(),
        user_id=100,
        object_key="sub.zip",
        status="GRADED",
        score=8.5,
        submitted_at=datetime(2026, 12, 1, 12, 0, 0),  # naive ICT (UTC+7)
        attempt_number=1,
        original_filename="sub.zip",
        user_source="MANAGE",
    )
    hw = HomeworkGradingRecord(
        id=sub.homework_id,
        title="Coding HW",
        description="",
        attachment_key=None,
        grading_rubric=None,
        lesson_slug="lesson-slug",
    )

    # Graded submission -> grading_status="GRADED", raw score, UTC timestamp
    result_pass = GradeResult(
        is_pass=True, score=8.5, feedback="Pass", score_details=[]
    )
    with patch(
        "modules.homework.infrastructure.adapters.manage_notifier.send_manage_submission_webhook",
        new_callable=AsyncMock,
    ) as mock_send:
        await notifier.notify_graded(sub, hw, result_pass)
        mock_send.assert_awaited_once()
        payload = mock_send.call_args.args[0]
        assert isinstance(payload, CodingSubmissionWebhookPayload)
        assert payload.type == "CODING"
        assert payload.grading_status == "GRADED"
        assert payload.score == 8.5
        assert payload.lesson_slug == "lesson-slug"
        assert payload.user_id == 100
        assert payload.submitted_at == datetime(2026, 12, 1, 5, 0, 0, tzinfo=UTC)

    # Low score graded submission -> still grading_status="GRADED" with raw score
    result_fail = GradeResult(
        is_pass=False, score=5.0, feedback="Fail", score_details=[]
    )
    with patch(
        "modules.homework.infrastructure.adapters.manage_notifier.send_manage_submission_webhook",
        new_callable=AsyncMock,
    ) as mock_send:
        await notifier.notify_graded(sub, hw, result_fail)
        mock_send.assert_awaited_once()
        payload = mock_send.call_args.args[0]
        assert payload.grading_status == "GRADED"
        assert payload.score == 5.0

    # Failed evaluation -> grading_status="FAILED", score=None
    with patch(
        "modules.homework.infrastructure.adapters.manage_notifier.send_manage_submission_webhook",
        new_callable=AsyncMock,
    ) as mock_send:
        await notifier.notify_failed(sub, hw, "Syntax error")
        mock_send.assert_awaited_once()
        payload = mock_send.call_args.args[0]
        assert payload.grading_status == "FAILED"
        assert payload.score is None

    # No lesson_slug -> skip
    hw_no_slug = replace(hw, lesson_slug=None)
    with patch(
        "modules.homework.infrastructure.adapters.manage_notifier.send_manage_submission_webhook",
        new_callable=AsyncMock,
    ) as mock_send:
        await notifier.notify_graded(sub, hw_no_slug, result_pass)
        mock_send.assert_not_called()

    # Exception during send does not raise
    with patch(
        "modules.homework.infrastructure.adapters.manage_notifier.send_manage_submission_webhook",
        side_effect=RuntimeError("Connection refused"),
    ):
        await notifier.notify_graded(sub, hw, result_pass)
        await notifier.notify_failed(sub, hw, "Some error")
