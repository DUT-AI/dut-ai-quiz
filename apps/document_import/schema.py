from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Option(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    label: str = Field(min_length=1)
    text: str = Field(min_length=1)


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1)
    options: list[Option] = Field(min_length=2)
    answer: str | None
    solution: str | None = Field(
        description="Explanation transcribed from the source, or null if absent."
    )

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
