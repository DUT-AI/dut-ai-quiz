from uuid import UUID

from pydantic import BaseModel, Field


class AnswerItem(BaseModel):
    question_id: UUID
    selected_option_id: str | None = None


class AttemptAnswersPatch(BaseModel):
    answers: list[AnswerItem] = Field(default_factory=list)


class FocusEventIn(BaseModel):
    event: str
    client_event_id: str
    client_ts: str | None = None
