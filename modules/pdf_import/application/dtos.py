from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from core.question_text import strip_question_number
from modules.question_bank.application.dtos import QuestionOptionInDTO
from modules.question_bank.domain.entities import PoolType


class DocumentDraft(BaseModel):
    content: str = Field(min_length=1)
    options: list[QuestionOptionInDTO] = Field(min_length=2)
    solution: str | None = None

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        value = strip_question_number(value)
        if not value:
            raise ValueError("Empty question")
        return value

    @field_validator("options")
    @classmethod
    def validate_options(
        cls, options: list[QuestionOptionInDTO]
    ) -> list[QuestionOptionInDTO]:
        if any(
            not opt.text.strip() or not opt.id or not opt.id.strip() for opt in options
        ):
            raise ValueError("Missing option label or text")
        if len({opt.id for opt in options}) != len(options):
            raise ValueError("Duplicate option labels")
        if sum(opt.is_correct for opt in options) > 1:
            raise ValueError("Expected at most one correct option")
        return options


class DocumentDraftsDTO(BaseModel):
    import_session_id: UUID
    file_name: str = Field(min_length=1, max_length=255)
    lesson_id: UUID | None = None
    pool_type: PoolType = PoolType.PRACTICE
    questions: list[DocumentDraft] = Field(min_length=1)


class ParsedQuestionPreview(BaseModel):
    content: str
    options: list[QuestionOptionInDTO] = Field(default_factory=list)
    solution: str | None = None
    confidence: float = 1.0


class PDFImportRequestDTO(BaseModel):
    question_delimiter: str = r"Câu \d+[:.]"
    option_prefixes: str = "A,B,C,D"
    correct_answer_marker: str = ""


class StartPdfImportResponseDTO(BaseModel):
    job_id: UUID
    status: str
    message: str
