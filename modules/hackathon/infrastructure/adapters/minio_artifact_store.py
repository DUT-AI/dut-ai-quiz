import os
import tempfile
from urllib.parse import unquote, urlparse
from urllib.request import urlretrieve

import boto3
from botocore.client import Config
from botocore.exceptions import BotoCoreError, ClientError

from core.config import s3_settings
from core.storage.keys import storage_key
from core.storage.transfer import copy_object_to_stream
from modules.hackathon.domain.interfaces import IArtifactStore


class MinioArtifactStore(IArtifactStore):
    def __init__(self) -> None:
        self._endpoint_url = s3_settings.s3_endpoint_url
        self._bucket_name = s3_settings.s3_bucket_name
        self._tiered_keys = s3_settings.s3_tiered_keys
        self._client = boto3.client(
            "s3",
            endpoint_url=self._endpoint_url,
            aws_access_key_id=s3_settings.s3_access_key,
            aws_secret_access_key=s3_settings.s3_secret_key,
            config=Config(
                signature_version="s3v4",
                user_agent_extra="DUT-AI-Quiz/1.0",
                request_checksum_calculation=s3_settings.s3_request_checksum_calculation,
                response_checksum_validation=s3_settings.s3_response_checksum_validation,
                s3={
                    "addressing_style": (
                        "path" if s3_settings.s3_force_path_style else "virtual"
                    )
                },
                retries={"max_attempts": 5, "mode": "standard"},
                connect_timeout=10,
                read_timeout=60,
            ),
            region_name=s3_settings.s3_region,
        )

    def object_key_from_reference(self, key_or_url: str) -> str:
        if not key_or_url or not key_or_url.strip():
            raise ValueError("Artifact reference must not be empty.")

        value = key_or_url.strip()
        parsed = urlparse(value)
        if parsed.scheme in {"http", "https", "s3"}:
            path_parts = [
                unquote(part) for part in parsed.path.split("/") if part.strip()
            ]
            if not path_parts:
                raise ValueError(f"Cannot resolve object key from URL: {value}")
            if path_parts[0] == self._bucket_name:
                path_parts = path_parts[1:]
            return storage_key("/".join(path_parts), tiered=self._tiered_keys)

        return storage_key(value.lstrip("/"), tiered=self._tiered_keys)

    def download_file(self, key_or_url: str, destination_path: str) -> None:
        destination_dir = os.path.dirname(destination_path) or "."
        os.makedirs(destination_dir, exist_ok=True)
        key = self.object_key_from_reference(key_or_url)

        try:
            fd, temp_path = tempfile.mkstemp(dir=destination_dir)
            try:
                with os.fdopen(fd, "wb") as handle:
                    copy_object_to_stream(self._client, self._bucket_name, key, handle)
                os.replace(temp_path, destination_path)
            except Exception:
                if os.path.exists(temp_path):
                    os.unlink(temp_path)
                raise
            return
        except (BotoCoreError, ClientError):
            parsed = urlparse(key_or_url)
            configured_endpoint = urlparse(self._endpoint_url)
            is_configured_s3_url = (
                parsed.scheme in {"http", "https"}
                and parsed.netloc == configured_endpoint.netloc
            )
            if parsed.scheme not in {"http", "https"} or is_configured_s3_url:
                raise

        urlretrieve(key_or_url, destination_path)

    def upload_file(
        self, source_path: str, key: str, content_type: str | None = None
    ) -> str:
        key = storage_key(key, tiered=self._tiered_keys)
        extra_args = {"ContentType": content_type} if content_type else None
        upload_kwargs: dict[str, object] = {
            "Filename": source_path,
            "Bucket": self._bucket_name,
            "Key": key,
        }
        if extra_args:
            upload_kwargs["ExtraArgs"] = extra_args

        self._client.upload_file(**upload_kwargs)
        return f"{self._endpoint_url}/{self._bucket_name}/{key}"
