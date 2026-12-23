"""Copy the currently configured Quiz bucket to a tiered destination bucket."""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import boto3
from botocore.config import Config
from dotenv import dotenv_values

from core.config.s3 import S3Settings
from core.storage.migration import migrate_bucket

ROOT = Path(__file__).resolve().parents[1]


def load_storage_settings(path: Path) -> S3Settings:
    if not path.is_file():
        raise ValueError(f"Configuration file does not exist: {path}")
    values = dotenv_values(path)
    groups = (
        ("S3_ENDPOINT", "MINIO_ENDPOINT"),
        ("S3_ACCESS_KEY", "MINIO_ACCESS_KEY"),
        ("S3_SECRET_KEY", "MINIO_SECRET_KEY"),
        ("S3_BUCKET_NAME", "MINIO_BUCKET_NAME"),
    )
    missing = [
        names[0] for names in groups if not any(values.get(key) for key in names)
    ]
    if missing:
        raise ValueError(f"Missing settings in {path.name}: {', '.join(missing)}")
    normalized: dict[str, Any] = {name.lower(): value for name, value in values.items()}
    aliases = groups + (
        ("S3_SECURE", "MINIO_SECURE"),
        ("S3_PUBLIC_ENDPOINT", "MINIO_PUBLIC_ENDPOINT"),
        ("S3_PUBLIC_SECURE", "MINIO_PUBLIC_SECURE"),
    )
    for names in aliases:
        for name in names:
            if values.get(name):
                normalized[names[0].lower()] = values[name]
                break
    normalized["_env_file"] = None
    settings = S3Settings(**normalized)
    if not settings.s3_is_configured:
        raise ValueError(f"Incomplete storage configuration in {path.name}")
    return settings


def make_client(settings: S3Settings, *, max_pool_connections: int = 32):
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.s3_region,
        config=Config(
            signature_version="s3v4",
            user_agent_extra="DUT-AI-Quiz/1.0",
            request_checksum_calculation=settings.s3_request_checksum_calculation,
            response_checksum_validation=settings.s3_response_checksum_validation,
            s3={
                "addressing_style": "path"
                if settings.s3_force_path_style
                else "virtual"
            },
            max_pool_connections=max_pool_connections,
            connect_timeout=5,
            read_timeout=30,
            retries={"max_attempts": 3, "mode": "standard"},
        ),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-env", type=Path, default=ROOT / ".env")
    parser.add_argument("--target-env", type=Path, required=True)
    parser.add_argument("--apply", action="store_true", help="Copy and verify objects")
    parser.add_argument(
        "--workers",
        type=int,
        default=16,
        help="Number of parallel copy workers (default: 16)",
    )
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be >= 1")

    source_settings = load_storage_settings(args.source_env)
    target_settings = load_storage_settings(args.target_env)
    if not target_settings.s3_tiered_keys:
        parser.error("The target configuration must set S3_TIERED_KEYS=true")
    if not target_settings.s3_force_path_style:
        parser.error("The target configuration must set S3_FORCE_PATH_STYLE=true")
    if (
        source_settings.s3_endpoint_url,
        source_settings.s3_bucket_name,
    ) == (
        target_settings.s3_endpoint_url,
        target_settings.s3_bucket_name,
    ):
        parser.error("Source and destination must be different storage locations")

    pool_size = max(32, args.workers * 2)
    source = make_client(source_settings, max_pool_connections=pool_size)
    target = make_client(target_settings, max_pool_connections=pool_size)
    started = time.monotonic()
    bytes_done = 0
    failed_done = 0

    def _progress(done: int, total: int, record: Any) -> None:
        nonlocal bytes_done, failed_done
        bytes_done += record.size
        if record.status == "failed":
            failed_done += 1
            print(
                f"[{done}/{total}] FAILED {record.source_key}: {record.error}",
                flush=True,
            )
        if done % 100 == 0 or done == total:
            elapsed = max(time.monotonic() - started, 1e-6)
            rate = done / elapsed
            mb_s = (bytes_done / (1024 * 1024)) / elapsed
            print(
                f"Progress: {done}/{total} ({rate:.1f} obj/s, {mb_s:.2f} MB/s, "
                f"failed={failed_done})",
                flush=True,
            )

    try:
        report = migrate_bucket(
            source,
            target,
            source_bucket=source_settings.s3_bucket_name,
            target_bucket=target_settings.s3_bucket_name,
            apply=args.apply,
            workers=args.workers,
            progress=_progress if args.apply else None,
        )
    finally:
        source.close()
        target.close()

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    path = args.report or ROOT / "output" / "s3-migration" / f"{stamp}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = asdict(report)
    payload.update(
        complete=report.complete,
        source_endpoint=source_settings.s3_endpoint_url,
        target_endpoint=target_settings.s3_endpoint_url,
        finished_at=datetime.now(UTC).isoformat(),
    )
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    counts = dict(Counter(row.status for row in report.records))
    print(
        f"Objects: {len(report.records)}; bytes: {sum(row.size for row in report.records)}"
    )
    print(f"Results: {counts}; source unchanged: {report.source_unchanged}")
    print(f"Report: {path}")
    print(
        "Source objects and application/database configuration have not been changed."
    )
    return 0 if not args.apply or report.complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
