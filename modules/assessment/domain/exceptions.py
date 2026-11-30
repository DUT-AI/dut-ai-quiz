from core.exceptions import (
    DomainValidationException,
    ForbiddenException,
    NotFoundException,
)


class AttemptNotFoundException(NotFoundException):
    message = "Not found or not completed"


class AttemptNotCompletedException(DomainValidationException):
    message = "Attempt is not completed"


class ReviewLockedException(ForbiddenException):
    message = "Chưa đến thời gian xem đáp án. Vui lòng chờ đến khi kỳ thi kết thúc."


class ExamNotFoundException(NotFoundException):
    message = "Exam not found"


class ExamNotStartedException(ForbiddenException):
    message = "Exam not started yet"


class ExamEndedException(ForbiddenException):
    message = "Exam ended"


class MaxAttemptsReachedException(ForbiddenException):
    message = "Max attempts reached"


class ExamNoQuestionsException(DomainValidationException):
    message = "No questions in exam"
