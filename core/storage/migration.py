"""Verified, non-destructive copying between two S3-compatible buckets."""

import hashlib
import tempfile
import time
from collections.abc import Callable, Generator
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

from botocore.exceptions import ClientError

from core.storage.keys import storage_key


@dataclass(frozen=True)
class SourceObject:
    key: str
    size: int
    etag: str


@dataclass
class ObjectCopyRecord:
    source_key: str
    target_key: str
    size: int
    status: Literal["planned", "copied", "verified_existing", "failed"]
    sha256: str = ""
    error: str = ""


@dataclass
class MigrationReport:
    source_bucket: str
    target_bucket: str
    applied: bool
    records: list[ObjectCopyRecord] = field(default_factory=list)
    source_unchanged: bool = True

    @property
    def complete(self) -> bool:
        return (
            self.applied
            and self.source_unchanged
            and all(
                row.status in {"copied", "verified_existing"} for row in self.records
            )
        )


def bucket_snapshot(client: Any, bucket: str) -> list[SourceObject]:
    objects = []
    for page in client.get_paginator("list_objects_v2").paginate(Bucket=bucket):
        for item in page.get("Contents", []):
            objects.append(SourceObject(item["Key"], int(item["Size"]), item["ETag"]))
    return sorted(objects, key=lambda item: item.key)


class _ByteWriter(Protocol):
    def write(self, data: bytes, /) -> int: ...


def _digest(stream: Any, destination: _ByteWriter | None = None) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    while chunk := stream.read(1024 * 1024):
        digest.update(chunk)
        size += len(chunk)
        if destination is not None:
            destination.write(chunk)
    return digest.hexdigest(), size


def _head_or_missing(client: Any, bucket: str, key: str) -> dict[str, Any] | None:
    for attempt in range(3):
        try:
            return client.head_object(Bucket=bucket, Key=key)
        except ClientError as exc:
            code = exc.response["Error"]["Code"]
            if code in {"404", "NoSuchKey", "NotFound"}:
                return None
            headers = exc.response.get("ResponseMetadata", {}).get("HTTPHeaders", {})
            if code == "403" and headers.get("server") == "cloudflare" and attempt < 2:
                time.sleep(0.5 * (attempt + 1))
                continue
            raise
    raise RuntimeError("Object HEAD did not return a result")


@contextmanager
def _storage_step(name: str) -> Generator[None, None, None]:
    try:
        yield
    except ClientError as exc:
        raise ValueError(f"{name}: {exc.response['Error']['Code']}") from exc


def _copy_one(
    source: Any,
    target: Any,
    source_bucket: str,
    target_bucket: str,
    item: SourceObject,
    *,
    tiered: bool = True,
) -> ObjectCopyRecord:
    key = storage_key(item.key, tiered=tiered)
    if item.size > 5 * 1024**3:
        raise ValueError("Object exceeds this script's 5 GiB single-PUT limit")
    with tempfile.SpooledTemporaryFile(max_size=8 * 1024**2) as local:
        with _storage_step("source_get"):
            try:
                response = source.get_object(
                    Bucket=source_bucket, Key=item.key, IfMatch=item.etag
                )
            except ClientError as exc:
                if exc.response["Error"]["Code"] != "AccessDenied":
                    raise
                response = source.get_object(Bucket=source_bucket, Key=item.key)
        with response["Body"] as body:
            source_digest, size = _digest(body, local)
        if size != item.size:
            raise ValueError("Source size changed during migration")

        with _storage_step("target_head"):
            existing = _head_or_missing(target, target_bucket, key)
        status: Literal["copied", "verified_existing"] = "verified_existing"
        if existing is None:
            local.seek(0)
            metadata_names = (
                "ContentType",
                "ContentEncoding",
                "ContentLanguage",
                "ContentDisposition",
                "CacheControl",
                "Expires",
                "Metadata",
            )
            attributes = {
                name: response[name] for name in metadata_names if name in response
            }
            with _storage_step("target_put"):
                uploaded = target.put_object(
                    Bucket=target_bucket,
                    Key=key,
                    Body=local,
                    ContentLength=size,
                    IfNoneMatch="*",
                    **attributes,
                )
            etag = uploaded["ETag"]
            status = "copied"
        else:
            if existing["ContentLength"] != size:
                raise ValueError(
                    "Destination exists with different size; not overwritten"
                )
            etag = existing["ETag"]

        with _storage_step("target_get"):
            destination = target.get_object(Bucket=target_bucket, Key=key, IfMatch=etag)
        with destination["Body"] as body:
            target_digest, target_size = _digest(body)
        if (target_digest, target_size) != (source_digest, size):
            raise ValueError("Destination checksum differs from source")
        return ObjectCopyRecord(item.key, key, size, status, sha256=source_digest)


def migrate_bucket(
    source: Any,
    target: Any,
    *,
    source_bucket: str,
    target_bucket: str,
    apply: bool,
    tiered: bool = True,
    workers: int = 1,
    progress: Callable[[int, int, ObjectCopyRecord], None] | None = None,
) -> MigrationReport:
    """Plan or copy every source object, then verify the source inventory is stable."""
    if workers < 1:
        raise ValueError("workers must be >= 1")
    source.head_bucket(Bucket=source_bucket)
    target.head_bucket(Bucket=target_bucket)
    snapshot = bucket_snapshot(source, source_bucket)
    keys = [storage_key(item.key, tiered=tiered) for item in snapshot]
    if len(set(keys)) != len(keys):
        raise ValueError("Multiple source keys map to the same destination key")

    report = MigrationReport(source_bucket, target_bucket, apply)
    if not apply:
        for item in snapshot:
            key = storage_key(item.key, tiered=tiered)
            report.records.append(ObjectCopyRecord(item.key, key, item.size, "planned"))
        return report

    def _run_item(item: SourceObject) -> ObjectCopyRecord:
        key = storage_key(item.key, tiered=tiered)
        try:
            return _copy_one(
                source,
                target,
                source_bucket,
                target_bucket,
                item,
                tiered=tiered,
            )
        except Exception as exc:
            return ObjectCopyRecord(
                item.key,
                key,
                item.size,
                "failed",
                error=str(exc),
            )

    total = len(snapshot)
    if workers == 1 or total <= 1:
        for done, item in enumerate(snapshot, start=1):
            record = _run_item(item)
            report.records.append(record)
            if progress is not None:
                progress(done, total, record)
    else:
        ordered: list[ObjectCopyRecord | None] = [None] * total
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(_run_item, item): idx for idx, item in enumerate(snapshot)
            }
            for done, future in enumerate(as_completed(futures), start=1):
                idx = futures[future]
                record = future.result()
                ordered[idx] = record
                if progress is not None:
                    progress(done, total, record)
        report.records = [record for record in ordered if record is not None]

    report.source_unchanged = bucket_snapshot(source, source_bucket) == snapshot
    return report
