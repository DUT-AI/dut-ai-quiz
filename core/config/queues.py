from core.config._base import CoreBaseSettings


class QueueSettings(CoreBaseSettings):
    """Background ARQ queue names."""

    hackathon_queue_name: str = "arq:hackathon"
    lesson_index_queue_name: str = "arq:lesson-index"
    homework_queue_name: str = "arq:homework"


queue_settings = QueueSettings()
