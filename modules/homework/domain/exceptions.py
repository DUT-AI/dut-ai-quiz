from core.exceptions import ServiceUnavailableException


class HomeworkWorkerUnavailableException(ServiceUnavailableException):
    message = "Worker chấm bài chưa sẵn sàng. Vui lòng thử lại sau."
