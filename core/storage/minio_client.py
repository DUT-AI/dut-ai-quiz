import io
from typing import Any
from urllib.parse import quote, urlparse, urlunparse

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from core.config import s3_settings
from core.storage.interface import IS3Client
from core.storage.keys import is_upload_image, storage_key
from core.storage.transfer import copy_object_to_stream


class MinioClient(IS3Client):
    """S3-compatible client supporting dual endpoints (internal I/O, public presigned URLs)."""

    def __init__(self) -> None:
        self._endpoint_url = s3_settings.s3_endpoint_url
        self._public_endpoint_url = s3_settings.s3_public_endpoint_url
        self._bucket_name = s3_settings.s3_bucket_name
        self._tiered_keys = s3_settings.s3_tiered_keys
        self._force_path_style = s3_settings.s3_force_path_style
        self._image_proxy_base_url = s3_settings.s3_image_proxy_base_url

        client_config = Config(
            signature_version="s3v4",
            user_agent_extra="DUT-AI-Quiz/1.0",
            request_checksum_calculation=s3_settings.s3_request_checksum_calculation,
            response_checksum_validation=s3_settings.s3_response_checksum_validation,
            s3={
                "addressing_style": (
                    "path" if s3_settings.s3_force_path_style else "virtual"
                )
            },
        )

        self._client = boto3.client(
            "s3",
            endpoint_url=self._endpoint_url,
            aws_access_key_id=s3_settings.s3_access_key,
            aws_secret_access_key=s3_settings.s3_secret_key,
            config=client_config,
            region_name=s3_settings.s3_region,
        )

        if (
            self._public_endpoint_url
            and self._public_endpoint_url != self._endpoint_url
        ):
            self._public_client = boto3.client(
                "s3",
                endpoint_url=self._public_endpoint_url,
                aws_access_key_id=s3_settings.s3_access_key,
                aws_secret_access_key=s3_settings.s3_secret_key,
                config=client_config,
                region_name=s3_settings.s3_region,
            )
        else:
            self._public_client = self._client

    @property
    def endpoint_url(self) -> str:
        return self._endpoint_url

    @property
    def public_endpoint_url(self) -> str:
        return self._public_endpoint_url

    def upload_fileobj(self, file_obj: Any, bucket: str, key: str) -> None:
        key = storage_key(key, tiered=self._tiered_keys)
        self._client.upload_fileobj(file_obj, bucket, key)

    def download_fileobj(self, bucket: str, key: str, file_obj: Any) -> None:
        key = storage_key(key, tiered=self._tiered_keys)
        copy_object_to_stream(self._client, bucket, key, file_obj)

    def read_object(self, bucket: str, key: str, *, max_bytes: int) -> bytes:
        key = storage_key(key, tiered=self._tiered_keys)
        output = io.BytesIO()
        try:
            copy_object_to_stream(
                self._client, bucket, key, output, max_bytes=max_bytes
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] in {"404", "NoSuchKey", "NotFound"}:
                raise FileNotFoundError("Storage object not found") from exc
            raise
        return output.getvalue()

    def delete_object(self, bucket: str, key: str) -> None:
        key = storage_key(key, tiered=self._tiered_keys)
        self._client.delete_object(Bucket=bucket, Key=key)

    def get_object_url(self, bucket: str, key: str) -> str:
        key = storage_key(key, tiered=self._tiered_keys)
        encoded_key = quote(key.lstrip("/"), safe="/")
        if (
            self._image_proxy_base_url
            and bucket == self._bucket_name
            and is_upload_image(key)
        ):
            return f"{self._image_proxy_base_url.rstrip('/')}/{encoded_key}"
        base_url = self._public_endpoint_url or self._endpoint_url
        if self._force_path_style:
            return f"{base_url}/{bucket}/{encoded_key}"

        parsed = urlparse(base_url)
        return urlunparse(
            parsed._replace(
                netloc=f"{bucket}.{parsed.netloc}",
                path=f"{parsed.path.rstrip('/')}/{encoded_key}",
            )
        )

    def generate_presigned_upload_url(
        self, bucket: str, key: str, content_type: str, expires_in: int = 3600
    ) -> str:
        key = storage_key(key, tiered=self._tiered_keys)
        return self._public_client.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": bucket,
                "Key": key,
                "ContentType": content_type,
            },
            ExpiresIn=expires_in,
            HttpMethod="PUT",
        )

    def generate_presigned_download_url(
        self, bucket: str, key: str, expires_in: int = 3600
    ) -> str:
        key = storage_key(key, tiered=self._tiered_keys)
        return self._public_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": key},
            ExpiresIn=expires_in,
            HttpMethod="GET",
        )
