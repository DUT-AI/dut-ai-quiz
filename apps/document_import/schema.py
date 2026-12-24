from typing import Self

from pydantic import BaseModel, Field, model_validator


class Option(BaseModel):
    label: str = Field(min_length=1)
    text: str = Field(min_length=1)


class Question(BaseModel):
    question: str = Field(min_length=1)
    options: list[Option] = Field(min_length=2)
    answer: str | None

    @model_validator(mode="after")
    def check_labels(self) -> Self:
        labels = [option.label for option in self.options]
        if len(set(labels)) != len(labels):
            raise ValueError("Duplicate option labels")
        if self.answer is not None and self.answer not in labels:
            raise ValueError("Answer must reference an option in the document")
        return self


class Extraction(BaseModel):
    questions: list[Question]
