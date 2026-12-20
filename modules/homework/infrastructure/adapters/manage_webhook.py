import asyncio

import httpx
from loguru import logger

from core.config import manage_settings
from core.security import UserSource
from modules.homework.application.dtos.homework import (
    CodingSubmissionWebhookPayload,
    GameSubmissionWebhookPayload,
    ManageSubmissionWebhookPayload,
)


def _normalize_user_source(user_source: UserSource | str) -> UserSource:
    if isinstance(user_source, str):
        try:
            return UserSource(user_source.upper())
        except ValueError:
            return UserSource.INTERNAL
    return user_source


async def send_manage_submission_webhook(
    payload: ManageSubmissionWebhookPayload,
    *,
    user_source: UserSource | str = UserSource.MANAGE,
) -> None:
    """Send a raw submission event (CODING or GAME) to DUT-AI Manage via Bearer auth."""
    normalized_source = _normalize_user_source(user_source)
    if normalized_source != UserSource.MANAGE:
        logger.debug(
            f"ℹ️ [Manage Webhook] Skip sending webhook for non-Manage user "
            f"{payload.user_id} (source={normalized_source})"
        )
        return

    base_url = manage_settings.manage_base_url.strip().rstrip("/")
    secret = manage_settings.quiz_webhook_secret.strip()
    if not base_url or not secret:
        logger.debug(
            "ℹ️ [Manage Webhook] Skip sending webhook: Manage URL or secret not configured"
        )
        return

    url = f"{base_url}/api/v1/homeworks/webhook/submission"
    body = payload.model_dump(mode="json")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {secret}",
    }

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, json=body, headers=headers)
            if resp.status_code == 200:
                logger.info(
                    f"✅ [Manage Webhook] Sent submission event: slug={payload.lesson_slug}, "
                    f"user_id={payload.user_id}, type={payload.type}"
                )
            else:
                logger.warning(
                    f"⚠️ [Manage Webhook] Server returned status {resp.status_code}: {resp.text}"
                )
    except Exception as exc:
        logger.warning(f"⚠️ [Manage Webhook] Failed to connect to Manage ({url}): {exc}")


_send_webhook_request = send_manage_submission_webhook


def dispatch_manage_submission_webhook(
    payload: ManageSubmissionWebhookPayload,
    *,
    user_source: UserSource | str = UserSource.MANAGE,
) -> None:
    """
    Non-blocking background dispatch of raw submission webhook to Manage.
    Chỉ gửi webhook đồng bộ đối với học viên thuộc hệ thống Manage (UserSource.MANAGE).
    """
    normalized_source = _normalize_user_source(user_source)
    if normalized_source != UserSource.MANAGE:
        logger.debug(
            f"ℹ️ [Manage Webhook] Skip dispatch for non-Manage user "
            f"{payload.user_id} (source={normalized_source})"
        )
        return

    try:
        loop = asyncio.get_running_loop()
        loop.create_task(
            _send_webhook_request(
                payload,
                user_source=normalized_source,
            )
        )
    except RuntimeError:
        pass


__all__ = [
    "CodingSubmissionWebhookPayload",
    "GameSubmissionWebhookPayload",
    "ManageSubmissionWebhookPayload",
    "dispatch_manage_submission_webhook",
    "send_manage_submission_webhook",
]
