from core.config._base import CoreBaseSettings


class AISettings(CoreBaseSettings):
    """Embedding, reranking, and generative AI settings."""

    embedding_enabled: bool = True
    embedding_provider: str = "dutai"
    embedding_api_url: str = "https://textembedding.dutai.io.vn/embed"
    embedding_api_key: str = ""
    embedding_model: str = "BAAI/bge-m3"
    embedding_dimensions: int = 1024
    embedding_batch_size: int = 16
    embedding_timeout_seconds: float = 60.0
    lesson_chunk_target_tokens: int = 250
    lesson_chunk_max_tokens: int = 400
    related_lesson_min_score: float = 0.25
    related_question_min_score: float = 0.5

    rerank_enabled: bool = True
    rerank_provider: str = "dutai"
    rerank_api_url: str = "https://textembedding.dutai.io.vn/rerank"
    rerank_api_key: str = ""
    rerank_model: str = "BAAI/bge-reranker-v2-m3"
    rerank_batch_size: int = 32
    rerank_timeout_seconds: float = 30.0

    gemini_api_key: str = ""


ai_settings = AISettings()
