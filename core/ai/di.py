import httpx
from dishka import Provider, Scope, provide

from core.ai.embedding_service import (
    DutAiEmbeddingService,
    LocalHashingEmbeddingService,
    OpenAICompatibleEmbeddingService,
)
from core.ai.interface import IEmbeddingService, IRerankService
from core.ai.rerank_service import (
    DisabledRerankService,
    DutAiRerankService,
    LocalRerankService,
)
from core.config import ai_settings


def create_embedding_service(client: httpx.AsyncClient) -> IEmbeddingService:
    provider = ai_settings.embedding_provider.casefold()
    if provider == "local":
        return LocalHashingEmbeddingService(ai_settings)
    if provider == "dutai":
        return DutAiEmbeddingService(client, ai_settings)
    return OpenAICompatibleEmbeddingService(client, ai_settings)


def create_rerank_service(client: httpx.AsyncClient) -> IRerankService:
    if (
        not ai_settings.rerank_enabled
        or ai_settings.rerank_provider.casefold() == "disabled"
    ):
        return DisabledRerankService()
    if ai_settings.rerank_provider.casefold() == "local":
        return LocalRerankService()
    return DutAiRerankService(client, ai_settings)


class AIProvider(Provider):
    """Dishka provider for shared embedding and rerank services."""

    @provide(scope=Scope.APP)
    def get_embedding_service(self, client: httpx.AsyncClient) -> IEmbeddingService:
        return create_embedding_service(client)

    @provide(scope=Scope.APP)
    def get_rerank_service(self, client: httpx.AsyncClient) -> IRerankService:
        return create_rerank_service(client)
