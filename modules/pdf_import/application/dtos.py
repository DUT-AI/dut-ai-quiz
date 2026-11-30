from uuid import UUID

from pydantic import BaseModel, Field

from modules.question_bank.application.dtos import QuestionOptionInDTO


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
