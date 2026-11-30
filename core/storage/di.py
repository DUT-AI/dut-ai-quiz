from dishka import Provider, Scope, provide

from core.storage.interface import IS3Client
from core.storage.minio_client import MinioClient


class StorageProvider(Provider):
    """Dishka provider for S3/MinIO object storage."""

    @provide(scope=Scope.APP)
    def get_s3_client(self) -> IS3Client:
        return MinioClient()
