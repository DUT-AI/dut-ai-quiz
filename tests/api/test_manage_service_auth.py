import pytest
from fastapi import HTTPException

from apps.api.deps import require_manage_service
from core.config import manage_settings


@pytest.mark.asyncio
async def test_manage_service_accepts_configured_bearer_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(manage_settings, "quiz_webhook_secret", "quiz-secret")
    monkeypatch.setattr(manage_settings, "manage_api_key", "manage-only-key")

    await require_manage_service("Bearer quiz-secret")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "authorization",
    [
        None,
        "",
        "quiz-secret",
        "Basic quiz-secret",
        "Bearer wrong-secret",
        "Bearer manage-only-key",
    ],
)
async def test_manage_service_rejects_invalid_credentials(
    monkeypatch: pytest.MonkeyPatch,
    authorization: str | None,
) -> None:
    monkeypatch.setattr(manage_settings, "quiz_webhook_secret", "quiz-secret")
    monkeypatch.setattr(manage_settings, "manage_api_key", "manage-only-key")

    with pytest.raises(HTTPException) as exc_info:
        await require_manage_service(authorization)

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_manage_service_fails_closed_without_configured_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(manage_settings, "quiz_webhook_secret", "")
    monkeypatch.setattr(manage_settings, "manage_api_key", "manage-only-key")

    with pytest.raises(HTTPException) as exc_info:
        await require_manage_service("Bearer any-value")

    assert exc_info.value.status_code == 503
