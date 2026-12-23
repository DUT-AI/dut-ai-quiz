from __future__ import annotations

import argparse
import mimetypes
from pathlib import Path
from urllib.parse import quote

import boto3
from botocore.client import Config

from core.config import s3_settings
from core.storage.keys import storage_key


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Upload a local file to the configured MinIO/S3 bucket."
    )
    parser.add_argument("file_path", help="Path to the local file")
    parser.add_argument(
        "object_key",
        help="Object key inside the bucket, for example hackathons/demo/public_test.csv",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source = Path(args.file_path).expanduser().resolve()
    if not source.is_file():
        raise SystemExit(f"File does not exist: {source}")

    object_key = args.object_key.strip().replace("\\", "/").lstrip("/")
    if not object_key:
        raise SystemExit("Object key must not be empty.")
    object_key = storage_key(object_key, tiered=s3_settings.s3_tiered_keys)

    required_settings = {
        "S3_ENDPOINT": s3_settings.s3_endpoint,
        "S3_ACCESS_KEY": s3_settings.s3_access_key,
        "S3_SECRET_KEY": s3_settings.s3_secret_key,
        "S3_BUCKET_NAME": s3_settings.s3_bucket_name,
    }
    missing = [name for name, value in required_settings.items() if not value]
    if missing:
        raise SystemExit(f"Missing S3 settings in .env: {', '.join(missing)}")

    endpoint = s3_settings.s3_endpoint_url
    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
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
        ),
        region_name=s3_settings.s3_region,
    )

    content_type = mimetypes.guess_type(source.name)[0] or "application/octet-stream"
    client.upload_file(
        str(source),
        s3_settings.s3_bucket_name,
        object_key,
        ExtraArgs={"ContentType": content_type},
    )
    # Use GetObject metadata: this gateway can reject otherwise valid HEAD requests.
    uploaded = client.get_object(Bucket=s3_settings.s3_bucket_name, Key=object_key)
    try:
        if uploaded["ContentLength"] != source.stat().st_size:
            raise SystemExit("Uploaded object size differs from the local file.")
    finally:
        uploaded["Body"].close()

    public_url = (
        f"{endpoint}/{s3_settings.s3_bucket_name}/{quote(object_key, safe='/')}"
    )
    print("Upload successful")
    print(f"S3 key: s3://{s3_settings.s3_bucket_name}/{object_key}")
    print(f"URL for the task form: {public_url}")
    print("A 403 response in the browser is normal when the bucket is private.")


if __name__ == "__main__":
    main()
