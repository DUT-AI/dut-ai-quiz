import asyncio

from core.config import s3_settings
from core.exceptions import AppException
from core.storage import IS3Client
from core.storage.interface import StorageObjectTooLargeError
from core.storage.keys import image_content_type, is_upload_image, storage_key
from modules.media.application.dtos import ImageContentDTO


class GetUploadImageUseCase:
    """Read uploaded images without exposing private documents or storage credentials."""

    def __init__(self, storage: IS3Client) -> None:
        self._storage = storage

    async def execute(self, key: str) -> ImageContentDTO:
        key = storage_key(key, tiered=s3_settings.s3_tiered_keys)
        if not is_upload_image(key):
            raise AppException("Đường dẫn ảnh không hợp lệ", 404)
        try:
            data = await asyncio.to_thread(
                self._storage.read_object,
                s3_settings.s3_bucket_name,
                key,
                max_bytes=12 * 1024 * 1024,
            )
        except FileNotFoundError as exc:
            raise AppException("Ảnh không tồn tại", 404) from exc
        except StorageObjectTooLargeError as exc:
            raise AppException("Ảnh vượt quá giới hạn 12 MB", 413) from exc
        return ImageContentDTO(data, image_content_type(key) or "image/png")
