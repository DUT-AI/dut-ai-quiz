from dishka import Provider, Scope, provide

from modules.question_bank.application.services import QuestionEmbeddingService
from modules.question_bank.application.use_cases import (
    AiRegenerateSolutionUseCase,
    AnswerQuestionUseCase,
    BulkCreateQuestionsUseCase,
    BulkDeleteQuestionsUseCase,
    CreateQuestionUseCase,
    CreateTagUseCase,
    DeleteQuestionUseCase,
    DeleteTagUseCase,
    FindRelatedQuestionsUseCase,
    GetQuestionUseCase,
    HeartbeatQuestionUseCase,
    ListQuestionsUseCase,
    ListTagsUseCase,
    PublishQuestionUseCase,
    UpdateQuestionUseCase,
)
from modules.question_bank.domain.interfaces import IQuestionRepository, ITagRepository
from modules.question_bank.infrastructure.repositories import (
    QuestionRepository,
    TagRepository,
)


class QuestionBankProvider(Provider):
    """Dishka DI provider for the Question Bank domain."""

    scope = Scope.REQUEST

    question_repo = provide(QuestionRepository, provides=IQuestionRepository)
    tag_repo = provide(TagRepository, provides=ITagRepository)

    question_embedding_service = provide(QuestionEmbeddingService, scope=Scope.APP)

    get_question_uc = provide(GetQuestionUseCase)
    list_questions_uc = provide(ListQuestionsUseCase)
    create_question_uc = provide(CreateQuestionUseCase)
    bulk_create_questions_uc = provide(BulkCreateQuestionsUseCase)
    update_question_uc = provide(UpdateQuestionUseCase)
    delete_question_uc = provide(DeleteQuestionUseCase)
    bulk_delete_questions_uc = provide(BulkDeleteQuestionsUseCase)
    answer_question_uc = provide(AnswerQuestionUseCase)
    find_related_questions_uc = provide(FindRelatedQuestionsUseCase)
    publish_question_uc = provide(PublishQuestionUseCase)
    heartbeat_question_uc = provide(HeartbeatQuestionUseCase)
    ai_regenerate_solution_uc = provide(AiRegenerateSolutionUseCase)

    list_tags_uc = provide(ListTagsUseCase)
    create_tag_uc = provide(CreateTagUseCase)
    delete_tag_uc = provide(DeleteTagUseCase)
