from uuid import UUID, uuid4

from core.exceptions import AppException
from modules.comment.domain.entities import CommentEntity, TargetType
from modules.comment.domain.interfaces import ICommentRepository
from modules.identity.application.services.user_service import UserService


class CreateCommentUseCase:
    def __init__(self, comment_repo: ICommentRepository, user_service: UserService):
        self._comment_repo = comment_repo
        self._user_service = user_service

    async def execute(
        self,
        user_id: int,
        target_type: TargetType,
        content: str,
        target_id: UUID | None = None,
        parent_id: UUID | None = None,
        image_urls: list[str] | None = None,
    ) -> CommentEntity:
        if len(content) > 5000:
            raise AppException(
                status_code=400, message="Nội dung không được vượt quá 5000 ký tự."
            )

        if image_urls and len(image_urls) > 3:
            raise AppException(
                status_code=400, message="Chỉ được phép đính kèm tối đa 3 hình ảnh."
            )

        if target_type == TargetType.lesson_qna and not target_id:
            raise AppException(
                status_code=400, message="Bình luận bài học yêu cầu target_id."
            )

        comment = CommentEntity(
            id=uuid4(),
            target_type=target_type,
            user_id=user_id,
            content=content,
            target_id=target_id,
            parent_id=parent_id,
            image_urls=image_urls or [],
        )

        created_comment = await self._comment_repo.create(comment)
        await self._user_service.resolve_authors([created_comment])
        return created_comment
