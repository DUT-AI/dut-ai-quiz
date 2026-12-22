from uuid import uuid4

from core.config import s3_settings
from core.exceptions import ServiceUnavailableException
from core.storage import IS3Client
from modules.media.application.dtos import PresignUploadOutDTO


class PresignUploadUseCase:
    """Use case to generate presigned upload URLs for S3-compatible storage."""

    def __init__(self, s3_client: IS3Client) -> None:
        self._s3_client = s3_client

    async def __call__(self, *, key: str, content_type: str) -> PresignUploadOutDTO:
        if not s3_settings.s3_is_configured:
            raise ServiceUnavailableException("S3 storage not configured")

        safe_key = key.strip("/") or f"uploads/{uuid4()}"

        url = self._s3_client.generate_presigned_upload_url(
            bucket=s3_settings.s3_bucket_name,
            key=safe_key,
            content_type=content_type,
            expires_in=3600,
        )
        public_url = self._s3_client.get_object_url(
            s3_settings.s3_bucket_name, safe_key
        )

        return PresignUploadOutDTO(
            presigned_url=url, key=safe_key, public_url=public_url
        )
