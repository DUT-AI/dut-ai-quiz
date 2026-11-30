from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class TargetType(StrEnum):
    system_feedback = "system_feedback"
    lesson_qna = "lesson_qna"


class ReactionType(StrEnum):
    like = "like"
    dislike = "dislike"


@dataclass
class CommentEntity:
    id: UUID
    target_type: TargetType
    user_id: int
    content: str
    target_id: UUID | None = None
    parent_id: UUID | None = None
    image_urls: list[str] = field(default_factory=list)
    like_count: int = 0
    dislike_count: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None

    # Extra fields loaded from joined user
    user_role: str | None = None
    user_name: str | None = None
    user_avatar: str | None = None

    # For tree structure in responses
    replies: list["CommentEntity"] = field(default_factory=list)


@dataclass
class CommentReactionEntity:
    comment_id: UUID
    user_id: int
    reaction_type: ReactionType
    created_at: datetime | None = None
