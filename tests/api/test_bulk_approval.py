from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from dishka import Provider, Scope, make_async_container
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from fastapi.testclient import TestClient

from apps.api.deps import UserContext, get_current_user
from apps.api.routers.pdf_import import router
from core.ai.interface import EmbeddingServiceError
from core.database import IUnitOfWork
from core.utils import now_utc
from modules.pdf_import.application.use_cases import ApproveQuestionUseCase
from modules.question_bank.application.services import (
    QuestionEmbeddingService,
    question_embedding_hash,
)
from modules.question_bank.domain.entities import (
    Difficulty,
    PoolType,
    QuestionEntity,
    QuestionOptionEntity,
    QuestionStatus,
)
from modules.question_bank.infrastructure.repositories.draft_question_review import (
    DraftQuestionReviewRepository,
)


def draft(correct=True):
    return QuestionEntity(
        id=uuid4(),
        content="Old",
        pool_type=PoolType.PRACTICE,
        difficulty=Difficulty.MEDIUM,
        solution=None,
        lesson_id=uuid4(),
        tags=[],
        options=[
            QuestionOptionEntity("A", "first", correct),
            QuestionOptionEntity("B", "second", False),
        ],
        created_by=7,
        created_at=now_utc(),
        status=QuestionStatus.DRAFT,
    )


@pytest.fixture
def review():
    repo, redis, uow, provider = AsyncMock(), AsyncMock(), AsyncMock(), AsyncMock()
    provider.enabled = True
    provider.model_name = "test"
    provider.embed.return_value = [[0.5, 0.1]]
    redis.get.return_value = "7"
    uc = ApproveQuestionUseCase(
        repo, redis, AsyncMock(), QuestionEmbeddingService(provider)
    )
    di = Provider(scope=Scope.REQUEST)
    di.provide(lambda: uc, provides=ApproveQuestionUseCase)
    di.provide(lambda: uow, provides=IUnitOfWork)
    app = FastAPI()
    setup_dishka(make_async_container(di), app)
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: UserContext(
        id=7, roles=["EDUCATOR"]
    )
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, repo, redis, uow, provider


def test_partial_approval_commits_before_releasing_only_successful_locks(review):
    client, repo, redis, uow, provider = review
    edited, missing, locked, plain = draft(), draft(False), draft(), draft()
    edited.embedding = [0.2, 0.3]
    edited.embedding_model = "test"
    edited.embedding_source_hash = question_embedding_hash(edited)
    drafts = {q.id: q for q in (edited, missing, locked, plain)}
    repo.get_draft.side_effect = lambda qid, for_update: drafts[qid]
    redis.get.side_effect = lambda key: "8" if str(locked.id) in key else "7"
    redis.delete.side_effect = lambda *keys: uow.commit.assert_awaited_once()
    items: list[dict[str, object]] = [
        {"question_id": str(q.id)} for q in (edited, missing, locked, plain)
    ]
    items[0].update(
        content="New",
        options=[
            {"id": "A", "text": "corrected", "is_correct": True, "fixed": True},
            {"id": "B", "text": "second", "is_correct": False},
        ],
        pool_type="EXAM",
        lesson_id=None,
        difficulty="HARD",
        solution="Why",
    )
    response = client.post(
        "/pdf-import/questions/approve-bulk", json={"questions": items}
    )
    assert response.status_code == 200, response.text
    assert [x["ok"] for x in response.json()] == [True, False, False, True]
    assert [x["question_id"] for x in response.json()] == [
        x["question_id"] for x in items
    ]
    assert repo.approve_draft.await_count == 2
    assert edited.lesson_id is None and edited.pool_type == PoolType.EXAM
    assert edited.difficulty == Difficulty.HARD and edited.solution == "Why"
    assert edited.options[0].fixed and edited.options[0].text == "corrected"
    for question in (edited, plain):
        assert question.embedding == [0.5, 0.1]
        assert question.embedding_source_hash == question_embedding_hash(question)
    assert provider.embed.await_count == 2
    assert all(call.kwargs["for_update"] for call in repo.get_draft.await_args_list)
    redis.delete.assert_awaited_once()
    assert set(redis.delete.await_args.args) == {
        f"lock:question:{edited.id}",
        f"lock:question:{plain.id}",
    }


def test_commit_failure_keeps_locks(review):
    client, repo, redis, uow, _ = review
    q = draft()
    repo.get_draft.return_value = q
    uow.commit.side_effect = RuntimeError("commit failed")
    result = client.post(
        "/pdf-import/questions/approve-bulk",
        json={"questions": [{"question_id": str(q.id)}]},
    )
    assert result.status_code == 500
    redis.delete.assert_not_awaited()


def test_single_approval_reuses_embedding_and_preserves_lesson(review):
    client, repo, redis, uow, provider = review
    q = draft()
    lesson_id = q.lesson_id
    q.embedding = [0.3]
    q.embedding_model = "test"
    q.embedding_source_hash = question_embedding_hash(q)
    repo.get_draft.return_value = q
    response = client.patch(
        f"/pdf-import/questions/{q.id}/approve", json={"solution": "New"}
    )
    assert response.status_code == 200
    assert q.lesson_id == lesson_id
    provider.embed.assert_not_awaited()
    uow.commit.assert_awaited_once()
    redis.delete.assert_awaited_once_with(f"lock:question:{q.id}")


def test_embedding_failure_keeps_draft(review):
    client, repo, redis, _, provider = review
    q = draft()
    repo.get_draft.return_value = q
    provider.embed.side_effect = EmbeddingServiceError("unavailable")
    response = client.patch(f"/pdf-import/questions/{q.id}/approve", json={})
    assert response.status_code == 409
    repo.approve_draft.assert_not_awaited()
    redis.delete.assert_not_awaited()


async def test_repository_locks_and_persists_publication():
    session = AsyncMock()
    repo = DraftQuestionReviewRepository(session)
    session.scalar.return_value = None
    q = draft()
    assert await repo.get_draft(q.id, for_update=True) is None
    assert "FOR UPDATE" in str(session.scalar.await_args.args[0])
    q.embedding = [0.1]
    q.lesson_id = None
    await repo.approve_draft(q)
    stmt = session.execute.await_args.args[0]
    params = stmt.compile().params
    assert params["status"] == QuestionStatus.PUBLIC
    assert params["embedding"] == [0.1] and params["lesson_id"] is None
    assert params["options"] == [opt.to_dict() for opt in q.options]
    assert params["review_locked_by"] is None
