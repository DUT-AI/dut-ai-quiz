from dishka import Provider, Scope, provide

from modules.comment.application.use_cases import (
    CreateCommentUseCase,
    DeleteCommentUseCase,
    GetCommentsUseCase,
    ToggleReactionUseCase,
)
from modules.comment.domain.interfaces import (
    ICommentReactionRepository,
    ICommentRepository,
)
from modules.comment.infrastructure.repositories.comment_reactions import (
    CommentReactionRepository,
)
from modules.comment.infrastructure.repositories.comments import CommentRepository


class CommentProvider(Provider):
    """Dishka provider for the comment & reaction domain."""

    comment_repo = provide(
        CommentRepository,
        scope=Scope.REQUEST,
        provides=ICommentRepository,
    )
    comment_reaction_repo = provide(
        CommentReactionRepository,
        scope=Scope.REQUEST,
        provides=ICommentReactionRepository,
    )

    create_comment_uc = provide(CreateCommentUseCase, scope=Scope.REQUEST)
    get_comments_uc = provide(GetCommentsUseCase, scope=Scope.REQUEST)
    toggle_reaction_uc = provide(ToggleReactionUseCase, scope=Scope.REQUEST)
    delete_comment_uc = provide(DeleteCommentUseCase, scope=Scope.REQUEST)
