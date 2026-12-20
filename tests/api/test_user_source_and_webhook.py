from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import Request

from apps.api.deps import UserContext, extract_auth_context_from_request
from core.config import auth_settings, manage_settings
from core.security import create_access_token
from modules.homework.application.dtos.homework import (
    CodingSubmissionWebhookPayload,
    GameSubmissionWebhookPayload,
)
from modules.homework.infrastructure.adapters.manage_webhook import (
    _send_webhook_request,
)
from modules.identity.domain.entities import UserEntity, UserSource


def test_user_entity_user_source():
    manage_user = UserEntity(
        id=10,
        email="student@example.com",
        role="student",
        google_id="gid1",
        user_source=UserSource.MANAGE,
    )
    assert manage_user.is_manage_user is True
    assert manage_user.user_source == UserSource.MANAGE

    google_user = UserEntity(
        id=20,
        email="guest@example.com",
        role="guest",
        google_id="gid2",
        user_source=UserSource.GOOGLE,
    )
    assert google_user.is_manage_user is False
    assert google_user.user_source == UserSource.GOOGLE


def test_user_context_user_source():
    ctx_manage = UserContext(id=1, roles=["STUDENT"], user_source=UserSource.MANAGE)
    assert ctx_manage.is_manage_user is True

    ctx_internal = UserContext(id=1, roles=["GUEST"], user_source=UserSource.INTERNAL)
    assert ctx_internal.is_manage_user is False


def test_jwt_user_source_extraction(monkeypatch):
    monkeypatch.setattr(auth_settings, "auth_dev_bypass", False)

    # Manage JWT
    token_manage = create_access_token(
        {"user_id": 9999999, "roles": ["STUDENT"], "user_source": "MANAGE"}
    )
    scope = {
        "type": "http",
        "headers": [(b"authorization", f"Bearer {token_manage}".encode())],
        "query_string": b"",
    }
    req = Request(scope)
    ctx = extract_auth_context_from_request(req)
    assert ctx is not None
    assert ctx.id == 9999999
    assert ctx.user_source == UserSource.MANAGE
    assert ctx.is_manage_user is True

    # Google/Internal JWT
    token_google = create_access_token(
        {"user_id": 10, "roles": ["GUEST"], "user_source": "GOOGLE"}
    )
    scope_g = {
        "type": "http",
        "headers": [(b"authorization", f"Bearer {token_google}".encode())],
        "query_string": b"",
    }
    req_g = Request(scope_g)
    ctx_g = extract_auth_context_from_request(req_g)
    assert ctx_g is not None
    assert ctx_g.id == 10
    assert ctx_g.user_source == UserSource.INTERNAL
    assert ctx_g.is_manage_user is False


@pytest.mark.asyncio
async def test_webhook_skipped_for_non_manage_user_even_with_low_id():
    payload = CodingSubmissionWebhookPayload(
        lesson_slug="test-lesson",
        submission_id="sub-1",
        user_id=5,
        exercise_id="ex-1",
        submitted_at=datetime(2026, 12, 1, 10, 0, 0),
        grading_status="GRADED",
        score=8.5,
        attempt_number=1,
        original_filename="main.zip",
    )
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        await _send_webhook_request(payload, user_source=UserSource.INTERNAL)
        mock_post.assert_not_called()


@pytest.mark.asyncio
async def test_webhook_sent_for_manage_user_with_bearer_and_raw_coding_payload(
    monkeypatch,
):
    monkeypatch.setattr(manage_settings, "manage_base_url", "http://localhost:8001")
    monkeypatch.setattr(manage_settings, "quiz_webhook_secret", "secret")

    payload = CodingSubmissionWebhookPayload(
        lesson_slug="test-lesson",
        submission_id="sub-1",
        user_id=2_500_000,
        exercise_id="ex-1",
        exercise_title="Bài 1",
        submitted_at=datetime(2026, 12, 1, 10, 0, 0),
        grading_status="GRADED",
        score=8.5,
        attempt_number=1,
        original_filename="main.zip",
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value.status_code = 200

        await _send_webhook_request(payload, user_source=UserSource.MANAGE)
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        body = call_args.kwargs["json"]
        headers = call_args.kwargs["headers"]

        assert headers["Authorization"] == "Bearer secret"
        assert "X-Webhook-Secret" not in headers
        assert body["type"] == "CODING"
        assert body["user_id"] == 2_500_000
        assert body["grading_status"] == "GRADED"
        assert body["score"] == 8.5
        assert "is_passed" not in body
        assert "details" not in body


@pytest.mark.asyncio
async def test_webhook_sent_for_manage_user_with_raw_game_payload(monkeypatch):
    monkeypatch.setattr(manage_settings, "manage_base_url", "http://localhost:8001")
    monkeypatch.setattr(manage_settings, "quiz_webhook_secret", "secret")

    payload = GameSubmissionWebhookPayload(
        lesson_slug="test-lesson",
        session_id="sess-1",
        user_id=42,
        completed_at=datetime(2026, 12, 1, 10, 0, 0),
        is_completed=False,
        answered_count=4,
        total_questions=10,
        correct_count=2,
        is_game_over=True,
        remaining_lives=0,
        final_score=20.0,
    )

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value.status_code = 200

        await _send_webhook_request(payload, user_source=UserSource.MANAGE)
        mock_post.assert_called_once()
        body = mock_post.call_args.kwargs["json"]
        assert body["type"] == "GAME"
        assert body["session_id"] == "sess-1"
        assert body["is_completed"] is False
        assert body["is_game_over"] is True
        assert body["remaining_lives"] == 0
        assert body["answered_count"] == 4
        assert body["total_questions"] == 10
        assert "is_passed" not in body
        assert "details" not in body
