from typing import Literal

from pydantic import AliasChoices, Field, field_validator

from core.config._base import CoreBaseSettings


class S3Settings(CoreBaseSettings):
    """S3-compatible object storage (MinIO/S3) settings."""

    s3_endpoint: str = Field(
        default="",
        validation_alias=AliasChoices("S3_ENDPOINT", "MINIO_ENDPOINT"),
    )
    s3_access_key: str = Field(
        default="",
        validation_alias=AliasChoices("S3_ACCESS_KEY", "MINIO_ACCESS_KEY"),
    )
    s3_secret_key: str = Field(
        default="",
        validation_alias=AliasChoices("S3_SECRET_KEY", "MINIO_SECRET_KEY"),
    )
    s3_region: str = "us-east-1"
    s3_bucket_name: str = Field(
        default="",
        validation_alias=AliasChoices("S3_BUCKET_NAME", "MINIO_BUCKET_NAME"),
    )
    s3_force_path_style: bool = True
    s3_tiered_keys: bool = False
    s3_image_proxy_base_url: str = ""
    s3_request_checksum_calculation: Literal["when_supported", "when_required"] = (
        "when_supported"
    )
    s3_response_checksum_validation: Literal["when_supported", "when_required"] = (
        "when_supported"
    )
    s3_secure: bool = Field(
        default=True,
        validation_alias=AliasChoices("S3_SECURE", "MINIO_SECURE"),
    )
    s3_public_endpoint: str = Field(
        default="",
        validation_alias=AliasChoices("S3_PUBLIC_ENDPOINT", "MINIO_PUBLIC_ENDPOINT"),
    )
    s3_public_secure: bool = Field(
        default=True,
        validation_alias=AliasChoices("S3_PUBLIC_SECURE", "MINIO_PUBLIC_SECURE"),
    )
    presigned_url_expire_seconds: int = 3600

    @field_validator("s3_endpoint", "s3_public_endpoint")
    @classmethod
    def normalize_s3_endpoint(cls, value: str) -> str:
        return value.strip().rstrip("/")

    @property
    def s3_endpoint_url(self) -> str:
        if not self.s3_endpoint:
            return ""
        if "://" in self.s3_endpoint:
            return self.s3_endpoint
        scheme = "https" if self.s3_secure else "http"
        return f"{scheme}://{self.s3_endpoint}"

    @property
    def s3_public_endpoint_url(self) -> str:
        if not self.s3_public_endpoint:
            return self.s3_endpoint_url
        if "://" in self.s3_public_endpoint:
            return self.s3_public_endpoint
        scheme = "https" if self.s3_public_secure else "http"
        return f"{scheme}://{self.s3_public_endpoint}"

    @property
    def s3_is_configured(self) -> bool:
        return bool(
            self.s3_endpoint_url
            and self.s3_access_key
            and self.s3_secret_key
            and self.s3_bucket_name
        )


s3_settings = S3Settings()
