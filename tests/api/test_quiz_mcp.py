from contextlib import asynccontextmanager
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from dishka import Provider, Scope, make_async_container
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from fastapi.testclient import TestClient

from apps.api.exceptions import setup_exception_handlers
from apps.api.quiz_mcp import mcp, mcp_app
from apps.api.routers.questions import router
from core.config import auth_settings
from core.config.auth import DEFAULT_JWT_SECRET
from core.security import create_access_token
from modules.learning.domain.interfaces import ILessonRepository
from modules.pdf_import.application.use_cases.document_drafts import (
    QueueDocumentDraftsUseCase,
)
from modules.question_bank.application.services import (
    QuestionEmbeddingService,
    question_embedding_hash,
)
from modules.question_bank.application.use_cases import (
    FindRelatedQuestionsUseCase,
    ListTagsUseCase,
)
from modules.question_bank.domain.entities import Difficulty, PoolType, QuestionStatus


def headers(role="EDUCATOR"):
    jwt = create_access_token({"user_id": 7, "roles": [role]})
    return {
        "Authorization": f"Bearer {jwt}",
        "Accept": "application/json, text/event-stream",
    }


def call(client, name, arguments):
    response = client.post(
        "/api/mcp/",
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["result"]


def question():
    return {
        "content": "Câu 1. 1 + 1?",
        "difficulty": "EASY",
        "pool_type": "GAME",
        "options": [
            {"id": "A", "text": "2", "is_correct": True, "fixed": True},
            {"id": "B", "text": "1", "is_correct": False},
        ],
        "solution": "2",
        "tags": ["Math"],
    }


@pytest.fixture(scope="module")
def mcp_client():
    settings = pytest.MonkeyPatch()
    settings.setattr(
        auth_settings, "jwt_secret_key", "test-signing-key-for-quiz-mcp-only"
    )

    @asynccontextmanager
    async def lifespan(app):
        async with mcp.session_manager.run():
            yield
        await app.state.dishka_container.close()

    sessions, questions, lessons, tags, uow, embedding, related = [
        AsyncMock() for _ in range(7)
    ]
    embedding.enabled = True
    embedding.model_name = "test"
    embedding.embed.return_value = [[0.2, 0.5]]
    tags.list_all.return_value = [SimpleNamespace(name="Math", id=uuid4())]
    lesson = SimpleNamespace(name="Math", id=uuid4(), slug="math")
    lessons.search_paginated.return_value = ([lesson], 1)
    related.execute.return_value = [{"id": uuid4(), "content": "1 + 1?", "score": 0.98}]
    queue = QueueDocumentDraftsUseCase(
        sessions, questions, lessons, uow, tags, QuestionEmbeddingService(embedding)
    )
    di = Provider(scope=Scope.REQUEST)
    di.provide(lambda: queue, provides=QueueDocumentDraftsUseCase)
    di.provide(lambda: lessons, provides=ILessonRepository)
    di.provide(lambda: ListTagsUseCase(tags), provides=ListTagsUseCase)
    di.provide(lambda: related, provides=FindRelatedQuestionsUseCase)
    app = FastAPI(lifespan=lifespan)
    setup_dishka(make_async_container(di), app)
    setup_exception_handlers(app)
    app.mount("/api/mcp", mcp_app)
    app.include_router(router, prefix="/api/v1")
    with TestClient(app, base_url="http://localhost:8076", headers=headers()) as client:
        yield client, queue
    settings.undo()


@pytest.fixture
def api(mcp_client):
    client, queue = mcp_client
    for mock in (queue.sessions, queue.questions, queue.uow, queue.lessons):
        mock.reset_mock(side_effect=True)
    return client, queue


def test_mcp_rejects_default_signing_key(api, monkeypatch):
    client, _ = api
    monkeypatch.setattr(auth_settings, "jwt_secret_key", DEFAULT_JWT_SECRET)
    assert client.post("/api/mcp/", json={}).status_code == 503


def test_mcp_requires_educator_bearer(api, monkeypatch):
    client, _ = api
    monkeypatch.setattr(auth_settings, "auth_dev_bypass", True)
    for auth, status in [
        ("", 401),
        ("Bearer invalid", 401),
        (headers("STUDENT")["Authorization"], 403),
    ]:
        assert (
            client.post(
                "/api/mcp/", headers={"Authorization": auth}, json={}
            ).status_code
            == status
        )


def test_mcp_rejects_oversized_stream_without_content_length(api):
    client, _ = api
    chunks = (b"x" * 1024 * 1024 for _ in range(5))
    response = client.post(
        "/api/mcp/", content=chunks, headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413


def test_tools_and_context(api):
    client, _ = api
    response = client.post(
        "/api/mcp/", json={"jsonrpc": "2.0", "method": "tools/list", "id": 1}
    )
    tools = {t["name"]: t for t in response.json()["result"]["tools"]}
    assert set(tools) == {
        "submit_question_drafts",
        "search_lessons",
        "list_tags",
        "check_duplicate_questions",
    }
    schema = tools["submit_question_drafts"]["inputSchema"]
    assert schema["properties"]["questions"]["maxItems"] == 100
    assert schema["$defs"]["DocumentDraft"]["properties"]["options"]["maxItems"] == 10
    assert (
        call(client, "search_lessons", {"query": "Math"})["structuredContent"]["items"][
            0
        ]["slug"]
        == "math"
    )
    assert call(client, "list_tags", {})["structuredContent"]["result"] == ["Math"]
    matches = call(client, "check_duplicate_questions", {"content": "1 + 1?"})[
        "structuredContent"
    ]["result"]
    assert matches[0]["score"] == 0.98


def test_submit_and_retry_through_http(api, monkeypatch):
    client, queue = api
    monkeypatch.setattr(auth_settings, "auth_dev_bypass", False)
    queue.sessions.create_once.side_effect = [True, False, False, False, False]
    session = str(uuid4())
    data = {
        "source_name": "Agent",
        "import_session_id": session,
        "questions": [question()],
    }
    receipt = call(client, "submit_question_drafts", data)["structuredContent"]
    assert receipt == {"count": 1, "import_session_id": session}
    saved = queue.questions.add_drafts.await_args.args[0][0]
    assert saved.status == QuestionStatus.DRAFT and saved.created_by == 7
    assert saved.created_at.utcoffset() == timedelta(0)
    assert saved.content == "1 + 1?" and saved.options[0].fixed
    assert saved.pool_type == PoolType.GAME and saved.difficulty == Difficulty.EASY
    assert saved.tags == [queue.tags.list_all.return_value[0].id]
    assert saved.embedding == [
        0.2,
        0.5,
    ] and saved.embedding_source_hash == question_embedding_hash(saved)
    queue.sessions.get.return_value = queue.sessions.create_once.await_args.args[0]
    body = {
        "file_name": "Agent",
        "import_session_id": session,
        "questions": [question()],
    }
    path = "/api/v1/questions/document-drafts"
    assert client.post(path, json=body).json() == receipt
    for change in (
        {"pool_type": "EXAM"},
        {"questions": [question(), question()]},
        {"questions": [dict(question(), solution="different")]},
    ):
        assert client.post(path, json={**body, **change}).status_code == 409
    queue.questions.add_drafts.assert_awaited_once()
    queue.uow.commit.assert_awaited_once()


def test_validation_limits(api):
    client, _ = api
    for items in (
        [],
        [question()] * 101,
        [dict(question(), content="x" * 10001)],
        [dict(question(), solution="x" * 10001)],
        [dict(question(), options=question()["options"] * 6)],
        [
            dict(
                question(),
                options=[
                    dict(question()["options"][0], text="x" * 2001),
                    question()["options"][1],
                ],
            )
        ],
        [dict(question(), options=[question()["options"][0]] * 2)],
    ):
        result = call(
            client,
            "submit_question_drafts",
            {"source_name": "Agent", "questions": items},
        )
        assert result["isError"]


def test_unknown_lesson_rolls_back(api):
    client, queue = api
    queue.sessions.create_once.return_value = True
    queue.lessons.get.return_value = None
    result = call(
        client,
        "submit_question_drafts",
        {
            "source_name": "Agent",
            "lesson_id": str(uuid4()),
            "questions": [question()],
        },
    )
    assert result["isError"]
    queue.uow.rollback.assert_awaited_once()
