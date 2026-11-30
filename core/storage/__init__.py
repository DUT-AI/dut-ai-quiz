"""Core object storage abstractions and S3/MinIO client."""

from core.storage.di import StorageProvider
from core.storage.interface import IS3Client
from core.storage.minio_client import MinioClient

__all__ = ["IS3Client", "MinioClient", "StorageProvider"]
