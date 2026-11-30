from typing import ClassVar

from pydantic import Field

from core.config._base import CoreBaseSettings


class HomeworkSettings(CoreBaseSettings):
    """Homework submission limits, grading policy, and LLM grading settings."""

    homework_grading_enabled: ClassVar[bool] = True
    homework_grading_model: ClassVar[str] = "gemma-4-31b-it"
    homework_grading_pass_score: ClassVar[float] = 7.0
    homework_grading_max_attachment_bytes: ClassVar[int] = 20 * 1024 * 1024
    homework_grading_max_source_bytes: ClassVar[int] = 5 * 1024 * 1024
    homework_grading_max_files: ClassVar[int] = 50
    homework_grading_max_archive_entries: ClassVar[int] = 500
    homework_plagiarism_threshold: ClassVar[float] = 0.8
    homework_max_file_size_bytes: ClassVar[int] = 20 * 1024 * 1024

    homework_grading_timeout_seconds: float = Field(default=900.0, gt=0)
    homework_grading_max_attempts: int = Field(default=3, ge=1, le=10)
    homework_grading_max_chunks: int = Field(default=32, ge=1, le=128)
    homework_grading_chunk_chars: int = Field(default=80_000, ge=1000)
    homework_notebook_output_max_chars: int = Field(default=25_000, ge=1000)

    homework_llm_provider: str = "openai"
    homework_llm_api_url: str = ""
    homework_llm_api_key: str = ""
    homework_llm_model: str = "ggml-org/gemma-4-e4b-it-GGUF:Q4_0"
    homework_llm_temperature: float = 0.1
    homework_llm_timeout_seconds: float = 120.0
    homework_llm_context_tokens: int = Field(default=66_816, ge=2048)
    homework_llm_max_output_tokens: int = Field(default=2048, ge=256)
    homework_llm_token_margin: int = Field(default=512, ge=0)
    homework_llm_max_tokenizer_bytes: int = Field(default=260_000, ge=4096)
    homework_llm_tokenizer_url: str = ""


homework_settings = HomeworkSettings()
