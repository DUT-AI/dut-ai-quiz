"""Core AI embedding and reranking abstractions and adapters."""

from core.ai.di import AIProvider, create_embedding_service, create_rerank_service
from core.ai.embedding_service import (
    DutAiEmbeddingService,
    LocalHashingEmbeddingService,
    OpenAICompatibleEmbeddingService,
)
from core.ai.interface import (
    EmbeddingServiceError,
    IEmbeddingService,
    IRerankService,
    RerankItem,
    RerankServiceError,
)
from core.ai.rerank_service import (
    DisabledRerankService,
    DutAiRerankService,
    LocalRerankService,
)

__all__ = [
    "AIProvider",
    "DisabledRerankService",
    "DutAiEmbeddingService",
    "DutAiRerankService",
    "EmbeddingServiceError",
    "IEmbeddingService",
    "IRerankService",
    "LocalHashingEmbeddingService",
    "LocalRerankService",
    "OpenAICompatibleEmbeddingService",
    "RerankItem",
    "RerankServiceError",
    "create_embedding_service",
    "create_rerank_service",
]
