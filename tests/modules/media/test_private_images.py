import io
from unittest.mock import Mock, patch

import pymupdf
import pytest
from PIL import Image

from core.config.s3 import S3Settings
from core.exceptions import AppException
from core.storage import IS3Client
from core.storage import minio_client as client_module
from core.storage.interface import StorageObjectTooLargeError
from modules.learning.infrastructure.pdf.lesson_pdf_renderer import LessonPdfRenderer
from modules.media.application.use_cases import get_upload_image as image_module


@pytest.fixture
def image_settings():
    return S3Settings(
        _env_file=None,
        S3_ENDPOINT="https://s3.test",
        S3_PUBLIC_ENDPOINT="https://s3.test",
        S3_ACCESS_KEY="test",
        S3_SECRET_KEY="test",
        S3_BUCKET_NAME="lms-dev",
        s3_tiered_keys=True,
        s3_image_proxy_base_url="/api/v1/uploads/images",
    )


@pytest.mark.asyncio
async def test_image_reader_only_reads_own_uploaded_image(image_settings):
    storage = Mock(spec=IS3Client)
    storage.read_object.return_value = b"image"
    with patch.object(image_module, "s3_settings", image_settings):
        result = await image_module.GetUploadImageUseCase(storage).execute(
            "uploads/a.png"
        )
    assert result.content == b"image"
    assert result.content_type == "image/png"
    storage.read_object.assert_called_once_with(
        "lms-dev", "ssd/uploads/a.png", max_bytes=12 * 1024 * 1024
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "key",
    [
        "hdd/homeworks/private.zip",
        "hdd/homeworks/private.png",
        "ssd/hackathons/private.png",
        "uploads/../homeworks/private.png",
        "uploads/a.html",
        "uploads/a\\b.png",
    ],
)
async def test_image_reader_cannot_expose_private_documents(key, image_settings):
    storage = Mock(spec=IS3Client)
    with patch.object(image_module, "s3_settings", image_settings):
        with pytest.raises(AppException):
            await image_module.GetUploadImageUseCase(storage).execute(key)
    storage.read_object.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [FileNotFoundError(), StorageObjectTooLargeError()])
async def test_image_reader_handles_missing_or_oversized_image(error, image_settings):
    storage = Mock(spec=IS3Client)
    storage.read_object.side_effect = error
    with patch.object(image_module, "s3_settings", image_settings):
        with pytest.raises(AppException):
            await image_module.GetUploadImageUseCase(storage).execute("uploads/a.png")


def test_public_image_reference_is_stable_but_archives_keep_s3_reference(
    image_settings,
):
    with (
        patch.object(client_module, "s3_settings", image_settings),
        patch.object(client_module.boto3, "client"),
    ):
        client = client_module.MinioClient()
        assert (
            client.get_object_url("lms-dev", "uploads/a.png")
            == "/api/v1/uploads/images/ssd/uploads/a.png"
        )
        assert (
            client.get_object_url("lms-dev", "homeworks/a.zip")
            == "https://s3.test/lms-dev/hdd/homeworks/a.zip"
        )


@pytest.mark.asyncio
async def test_pdf_reads_private_images_with_storage_credentials(
    image_settings, monkeypatch
):
    from modules.learning.infrastructure.pdf import lesson_pdf_renderer as pdf_module

    monkeypatch.setattr(pdf_module, "s3_settings", image_settings)
    data = io.BytesIO()
    Image.new("RGB", (40, 20), "green").save(data, format="PNG")
    storage = Mock(spec=IS3Client)
    storage.read_object.return_value = data.getvalue()
    result = await LessonPdfRenderer(storage).render(
        "Private image",
        "# Lesson\n\n![image.png](/api/v1/uploads/images/ssd/uploads/a.png)",
    )
    storage.read_object.assert_called_once_with(
        "lms-dev", "ssd/uploads/a.png", max_bytes=12 * 1024 * 1024
    )
    with pymupdf.open(stream=result, filetype="pdf") as document:
        assert any(page.get_image_info() for page in document)
