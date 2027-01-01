from typing import Annotated
from uuid import UUID, uuid4

from dishka import AsyncContainer
from fastapi import HTTPException, Request
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import BaseModel, Field, StringConstraints
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from apps.api.deps import user_from_access_token
from core.ai.interface import EmbeddingServiceError
from core.config import ai_settings, app_settings, auth_settings
from core.config.auth import DEFAULT_JWT_SECRET
from core.exceptions import AppException
from core.security.auth_types import UserRole
from modules.learning.domain.interfaces import ILessonRepository
from modules.pdf_import.application.dtos import DocumentDraftsDTO, DraftBatch
from modules.pdf_import.application.use_cases.document_drafts import (
    QueueDocumentDraftsUseCase,
)
from modules.question_bank.application.use_cases import (
    FindRelatedQuestionsUseCase,
    ListTagsUseCase,
)
from modules.question_bank.domain.entities import PoolType


class EducatorBearerAuth:
    """Authenticate every MCP request, independently of browser cookies and dev bypass."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            not auth_settings.jwt_secret_key.strip()
            or auth_settings.jwt_secret_key == DEFAULT_JWT_SECRET
        ):
            await JSONResponse(
                {"detail": "MCP requires a configured JWT signing key"}, 503
            )(scope, receive, send)
            return
        request = Request(scope)
        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        try:
            if scheme.lower() != "bearer" or not token.strip():
                raise HTTPException(401)
            user = user_from_access_token(token.strip())
        except HTTPException:
            response = JSONResponse(
                {"detail": "Educator access token required"},
                401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return
        if user.id <= 0 or not user.has_any_role(UserRole.ADMIN, UserRole.EDUCATOR):
            await JSONResponse({"detail": "Educator or admin role required"}, 403)(
                scope, receive, send
            )
            return
        request.state.mcp_user_id = user.id
        await self.app(scope, receive, send)


mcp = FastMCP(
    "DUT-AI Quiz",
    streamable_http_path="/",
    stateless_http=True,
    json_response=True,
    max_request_body_size=4 * 1024 * 1024,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            host.strip()
            for host in app_settings.mcp_allowed_hosts.split(",")
            if host.strip()
        ],
        allowed_origins=app_settings.cors_origin_list,
    ),
)
mcp_app = mcp.streamable_http_app()
mcp_app.add_middleware(EducatorBearerAuth)


def _request(ctx: Context) -> Request:
    request = ctx.request_context.request
    if not isinstance(request, Request):
        raise RuntimeError("MCP HTTP request required")
    return request


class DraftReceipt(BaseModel):
    import_session_id: UUID
    count: int


@mcp.tool()
async def submit_question_drafts(
    ctx: Context,
    source_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
    ],
    questions: DraftBatch,
    lesson_id: UUID | None = None,
    pool_type: PoolType = PoolType.PRACTICE,
    import_session_id: UUID | None = None,
) -> DraftReceipt:
    """Queue structured questions for educator review. Reuse the same session UUID for retries.
    Use names from list_tags. A per-question pool_type overrides the batch default.
    """
    request = _request(ctx)
    container: AsyncContainer = request.state.dishka_container
    queue = await container.get(QueueDocumentDraftsUseCase)
    data = DocumentDraftsDTO(
        file_name=source_name,
        questions=questions,
        lesson_id=lesson_id,
        pool_type=pool_type,
        import_session_id=import_session_id or uuid4(),
    )
    try:
        count = await queue.execute(data, request.state.mcp_user_id)
    except AppException as exc:
        raise ValueError(exc.message) from exc
    return DraftReceipt(import_session_id=data.import_session_id, count=count)


class LessonMatch(BaseModel):
    id: UUID
    name: str
    slug: str | None


class LessonMatches(BaseModel):
    total: int
    items: list[LessonMatch]


class DuplicateMatch(BaseModel):
    id: UUID
    content: str
    score: float


@mcp.tool()
async def search_lessons(
    ctx: Context,
    query: Annotated[str, Field(max_length=200)] = "",
    page: Annotated[int, Field(ge=1, le=10000)] = 1,
) -> LessonMatches:
    """Find lessons by name or slug and return their IDs, 20 per page."""
    lessons = await _request(ctx).state.dishka_container.get(ILessonRepository)
    items, total = await lessons.search_paginated(search=query, page=page, page_size=20)
    return LessonMatches(
        total=total,
        items=[
            LessonMatch(id=item.id, name=item.name, slug=item.slug) for item in items
        ],
    )


@mcp.tool()
async def list_tags(ctx: Context) -> list[str]:
    """List existing tag names accepted by submit_question_drafts."""
    tags = await _request(ctx).state.dishka_container.get(ListTagsUseCase)
    return sorted(tag.name for tag in await tags.execute())


@mcp.tool()
async def check_duplicate_questions(
    ctx: Context,
    content: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)
    ],
    pool_type: PoolType | None = None,
) -> list[DuplicateMatch]:
    """Check one proposed question against published questions using semantic similarity."""
    related = await _request(ctx).state.dishka_container.get(
        FindRelatedQuestionsUseCase
    )
    try:
        matches = await related.execute(
            content=content,
            pool_type=pool_type,
            limit=5,
            min_score=ai_settings.related_question_min_score,
        )
    except EmbeddingServiceError as exc:
        raise ValueError("Duplicate checking is temporarily unavailable") from exc
    return [DuplicateMatch.model_validate(item) for item in matches]
