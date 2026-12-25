import abc
from typing import Protocol
from uuid import UUID

from modules.pdf_import.domain.entities import ImportSessionEntity


class IImportSessionRepository(Protocol):
    async def create_once(self, entity: ImportSessionEntity) -> bool: ...

    async def create(self, entity: ImportSessionEntity) -> ImportSessionEntity: ...

    async def get_by_id(self, session_id: UUID) -> ImportSessionEntity | None: ...

    async def update(self, entity: ImportSessionEntity) -> ImportSessionEntity: ...

    async def get(self, session_id: UUID) -> ImportSessionEntity | None: ...

    async def update_status(
        self,
        session_id: UUID,
        status: str,
        error_message: str | None = None,
    ) -> None: ...

    async def update_progress(
        self,
        session_id: UUID,
        total_questions: int,
        processed_questions: int,
    ) -> None: ...


class IPdfImportQueue(abc.ABC):
    @abc.abstractmethod
    async def check_job_existing(self, pdf_bytes: bytes, user_id: int) -> None:
        pass

    @abc.abstractmethod
    async def enqueue_parse_pdf(
        self,
        job_id: UUID,
        file_path: str,
        user_id: int,
        lesson_id: str | None,
        target_scope: str | None,
        password: str | None,
    ) -> None:
        pass


class IPdfParserStrategy(abc.ABC):
    @abc.abstractmethod
    async def parse(
        self, pdf_bytes: bytes, password: str | None = None, **kwargs
    ) -> list:
        pass
