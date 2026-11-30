from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID

from app.core.datetime_utils import now_ict
from pydantic import BaseModel, Field, model_validator


class SubmissionGradingStatus(StrEnum):
    GRADING = "GRADING"
    GRADED = "GRADED"
    FAILED = "FAILED"
    UPLOADED = "UPLOADED"


class GradingCriterion(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_]{1,49}$")
    criterion: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=1, max_length=1000)
    weight: float = Field(gt=0, le=10)


class HomeworkRubric(BaseModel):
    topic: str
    objective: str = ""
    required_files: list[str] = Field(default_factory=list)
    requirements: list[str] = Field(default_factory=list)
    allowed_libraries: list[str] = Field(default_factory=list)
    forbidden_libraries: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    criteria: list[GradingCriterion] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def normalize_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if "topic" not in data and "title" in data:
                data["topic"] = data["title"]
            if not data.get("objective") and "description" in data:
                data["objective"] = data["description"]
        return data

    @property
    def title(self) -> str:
        return self.topic

    @model_validator(mode="after")
    def validate_criteria(self) -> "HomeworkRubric":
        ids = [item.id for item in self.criteria]
        if len(ids) != len(set(ids)):
            raise ValueError("Rubric criteria contain duplicate IDs")
        return self


class CriterionEvaluation(BaseModel):
    id: str
    status: bool
    description: str


class ChecklistEvaluation(BaseModel):
    evaluations: list[CriterionEvaluation]

    @model_validator(mode="before")
    @classmethod
    def deduplicate_evaluations(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        raw = data.get("evaluations")
        if not isinstance(raw, list):
            return data
        seen: dict[str, dict[str, Any]] = {}
        order: list[str] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            item_id = item.get("id")
            if not item_id or not isinstance(item_id, str):
                continue
            clean_id = item_id.strip()
            item["id"] = clean_id
            seen[clean_id] = item
            if clean_id not in order:
                order.append(clean_id)
        data["evaluations"] = [seen[k] for k in order]
        return data

    @model_validator(mode="after")
    def require_unique_criteria(self) -> "ChecklistEvaluation":
        ids = [item.id for item in self.evaluations]
        if len(ids) != len(set(ids)):
            raise ValueError("Grading criteria contain duplicate IDs")
        return self

    def get(self, criterion_id: str) -> CriterionEvaluation:
        return next(item for item in self.evaluations if item.id == criterion_id)

    def replace(self, value: CriterionEvaluation) -> None:
        self.evaluations = [
            value if item.id == value.id else item for item in self.evaluations
        ]


class CriterionEvidence(BaseModel):
    id: str
    evidence: str = Field(max_length=1200)


class ChunkEvidence(BaseModel):
    findings: list[CriterionEvidence] = Field(max_length=10)

    @model_validator(mode="before")
    @classmethod
    def normalize_and_merge_findings(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        raw = data.get("findings")
        if not isinstance(raw, list):
            return data
        merged: dict[str, str] = {}
        order: list[str] = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            item_id = item.get("id")
            if not item_id or not isinstance(item_id, str):
                continue
            clean_id = item_id.strip()
            evidence = str(item.get("evidence", "")).strip()
            if clean_id not in merged:
                merged[clean_id] = evidence[:1200]
                order.append(clean_id)
            else:
                combined = f"{merged[clean_id]}\n---\n{evidence}"
                merged[clean_id] = combined[:1200]
        data["findings"] = [{"id": k, "evidence": merged[k]} for k in order[:10]]
        return data

    @model_validator(mode="after")
    def require_unique_ids(self) -> "ChunkEvidence":
        ids = [item.id for item in self.findings]
        if len(ids) != len(set(ids)):
            raise ValueError("Evidence contains duplicate criterion IDs")
        return self


@dataclass(frozen=True, slots=True)
class SourceFile:
    name: str
    content: str


@dataclass(frozen=True, slots=True)
class HomeworkGradingRecord:
    id: UUID
    title: str
    description: str
    attachment_key: str | None
    grading_rubric: dict[str, Any] | None
    lesson_id: UUID | None = None
    lesson_slug: str | None = None


@dataclass(frozen=True, slots=True)
class SubmissionGradingRecord:
    id: UUID
    homework_id: UUID
    user_id: int
    object_key: str
    status: str
    score: float | None
    submitted_at: datetime = field(default_factory=now_ict)
    attempt_number: int = 1
    original_filename: str = ""
    user_source: str = "MANAGE"


@dataclass(frozen=True, slots=True)
class StoredFingerprint:
    user_id: int
    file_name: str
    fingerprints: frozenset[str]


@dataclass(frozen=True, slots=True)
class GradeResult:
    is_pass: bool
    score: float
    feedback: str
    score_details: list[dict[str, Any]]
