from uuid import UUID

from pydantic import BaseModel, Field

from modules.question_bank.domain.entities import Difficulty, PoolType, QuestionStatus


class QuestionOptionInDTO(BaseModel):
    id: str | None = None
    text: str
    is_correct: bool
    fixed: bool = False


class QuestionCreateDTO(BaseModel):
    pool_type: PoolType
    difficulty: Difficulty = Difficulty.EASY
    content: str = ""
    options: list[QuestionOptionInDTO] = Field(default_factory=list)
    solution: str | None = None
    lesson_id: UUID | None = None
    tags: list[UUID] = Field(default_factory=list)
    created_by: int | None = None


class QuestionUpdateDTO(BaseModel):
    pool_type: PoolType | None = None
    difficulty: Difficulty | None = None
    content: str | None = None
    options: list[QuestionOptionInDTO] | None = None
    solution: str | None = None
    lesson_id: UUID | None = None
    tags: list[UUID] | None = None
    created_by: int | None = None


class QuestionListQueryDTO(BaseModel):
    pool_type: PoolType | None = None
    difficulty: Difficulty | None = None
    lesson_id: UUID | None = None
    tag: str | None = None
    import_session_id: UUID | None = None
    status: QuestionStatus | None = None
    related_questions: bool | None = None
    search: str | None = None
    offset: int = 0
    limit: int = 50


class QuestionBulkItemDTO(BaseModel):
    question: str
    options: list[QuestionOptionInDTO]
    solution: str | None = None
    difficulty: Difficulty | None = None
    pool_type: PoolType | None = None
    tags: list[str] = Field(default_factory=list)


class QuestionBulkCreateDTO(BaseModel):
    questions: list[QuestionBulkItemDTO]
    pool_type: PoolType = PoolType.PRACTICE
    difficulty: Difficulty = Difficulty.EASY
    lesson_id: UUID | None = None
    tags: list[UUID] = Field(default_factory=list)
    created_by: int | None = None


class TagCreateDTO(BaseModel):
    name: str
