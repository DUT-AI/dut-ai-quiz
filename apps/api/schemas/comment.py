from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from core.utils import now_utc
from modules.comment.domain.entities import CommentEntity, ReactionType, TargetType


class CommentCreate(BaseModel):
    target_type: TargetType
    target_id: UUID | None = None
    parent_id: UUID | None = None
    content: str = Field(..., max_length=5000)
    image_urls: list[str] = Field(default_factory=list, max_length=3)


class CommentResponse(BaseModel):
    id: UUID
    target_type: TargetType
    target_id: UUID | None = None
    parent_id: UUID | None = None
    user_id: int
    user_name: str | None = None
    user_avatar: str | None = None
    user_role: str | None = None
    content: str
    image_urls: list[str] = []
    like_count: int
    dislike_count: int
    created_at: datetime
    updated_at: datetime
    replies: list["CommentResponse"] = []

    @classmethod
    def from_entity(cls, entity: CommentEntity) -> "CommentResponse":
        return cls(
            id=entity.id,
            target_type=entity.target_type,
            target_id=entity.target_id,
            parent_id=entity.parent_id,
            user_id=entity.user_id,
            user_name=entity.user_name,
            user_avatar=entity.user_avatar,
            user_role=entity.user_role,
            content=entity.content,
            image_urls=entity.image_urls or [],
            like_count=entity.like_count,
            dislike_count=entity.dislike_count,
            created_at=entity.created_at or now_utc(),
            updated_at=entity.updated_at or now_utc(),
            replies=[cls.from_entity(r) for r in (entity.replies or [])],
        )


class ToggleReactionRequest(BaseModel):
    reaction_type: ReactionType


class PaginatedCommentsResponse(BaseModel):
    data: list[CommentResponse]
    total: int
    limit: int
    offset: int
