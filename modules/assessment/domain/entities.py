import dataclasses
import random
from datetime import datetime
from uuid import UUID

from core.utils import now_ict
from modules.assessment.domain.exceptions import (
    ExamEndedException,
    ExamNotFoundException,
    ExamNotStartedException,
)
from modules.assessment.domain.value_objects import (
    AttemptStatus,
    ExamAccessScope,
    ShuffledExamResult,
    ShuffledOption,
    ShuffledQuestion,
    ShuffledSnapshot,
)
from modules.question_bank.domain.entities import QuestionEntity


@dataclasses.dataclass
class AttemptEntity:
    id: UUID
    exam_id: UUID
    user_id: int
    started_at: datetime
    completed_at: datetime | None
    expires_at: datetime
    score: float | None
    status: AttemptStatus
    tab_out_count: int
    shuffle_seed: int | None
    shuffle_snapshot: ShuffledSnapshot | None
    correct_count: int | None = None
    total_questions: int | None = None

    def score_attempt(
        self,
        questions: list[QuestionEntity],
        answers_by_question_id: dict[UUID, str | None],
    ) -> float:
        n = len(questions)
        self.total_questions = n
        if n == 0:
            self.correct_count = 0
            self.score = 0.0
            return 0.0
        per = 10.0 / n
        correct = 0
        for q in questions:
            sel = answers_by_question_id.get(q.id)
            if sel is None:
                continue
            for opt in q.options:
                if opt.id == sel and opt.is_correct:
                    correct += 1
                    break
        self.correct_count = correct
        total = round(min(correct * per, 10.0), 2)
        self.score = total
        return total


@dataclasses.dataclass
class AttemptAnswerEntity:
    id: UUID
    attempt_id: UUID
    question_id: UUID
    selected_option_id: str | None


@dataclasses.dataclass
class FocusEventEntity:
    id: UUID
    attempt_id: UUID
    client_event_id: str
    event: str
    received_at: datetime


@dataclasses.dataclass
class ExamEntity:
    id: UUID
    title: str
    description: str
    start_time: datetime | None
    end_time: datetime | None
    duration_minutes: int
    max_attempts: int
    is_published: bool
    created_by: int
    participant_ids: list[int]
    access_scope: ExamAccessScope = ExamAccessScope.PUBLIC
    show_answers: bool = False

    def can_access(self, user_id: int | None) -> bool:
        """Kiểm tra quyền truy cập bài thi: Creator hoặc PUBLIC hoặc nằm trong danh sách RESTRICTED."""
        if self.access_scope == ExamAccessScope.PUBLIC:
            return True
        if user_id is None:
            return False
        if user_id == self.created_by:
            return True
        return bool(self.participant_ids and user_id in self.participant_ids)

    def check_can_start(self, user_id: int | None = None):
        if not self.is_published:
            raise ExamNotFoundException()

        now = now_ict()
        if self.start_time and self.start_time > now:
            raise ExamNotStartedException()

        if self.end_time and self.end_time < now:
            raise ExamEndedException()

        if not self.can_access(user_id):
            raise ExamNotFoundException()

    def check_review_lock_status(self) -> bool:
        return not self.show_answers

    def build_shuffled_exam_payload(
        self,
        questions_in_order: list[QuestionEntity],
        seed: int,
    ) -> ShuffledExamResult:
        rng = random.Random(seed)
        ordered = list(questions_in_order)
        rng.shuffle(ordered)

        snapshot_options = {}
        presentation = []

        for q in ordered:
            # Map options to ShuffledOption (stripping is_correct)
            opts = [
                ShuffledOption(
                    id=o.id,
                    text=o.text,
                    fixed=o.fixed,
                )
                for o in q.options
            ]
            # Shuffle non-fixed options while preserving positions of fixed options
            non_fixed_opts = [o for o in opts if not o.fixed]
            rng.shuffle(non_fixed_opts)

            non_fixed_iter = iter(non_fixed_opts)
            shuffled_opts = []
            for o in opts:
                if o.fixed:
                    shuffled_opts.append(o)
                else:
                    shuffled_opts.append(next(non_fixed_iter))

            snapshot_options[str(q.id)] = [o.id for o in shuffled_opts]
            presentation.append(
                ShuffledQuestion(
                    question_id=str(q.id),
                    content=q.content,
                    options=shuffled_opts,
                    tags=[str(t) for t in q.tags],
                )
            )

        snapshot = ShuffledSnapshot(
            question_order=[str(q.id) for q in ordered],
            options=snapshot_options,
        )
        return ShuffledExamResult(presentation=presentation, snapshot=snapshot)
