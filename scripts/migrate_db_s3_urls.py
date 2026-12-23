"""Migrate S3 objects referenced by database URLs and rewrite URLs to the new S3 bucket."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import mimetypes
import re
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urlsplit

import asyncpg
from botocore.exceptions import ClientError
from dotenv import dotenv_values

from core.storage.keys import storage_key
from core.storage.migration import _head_or_missing
from scripts.migrate_s3 import load_storage_settings, make_client

ROOT = Path(__file__).resolve().parents[1]

# Tables/columns eligible for S3 URL migration (excludes historical error logs like grading_error).
TARGET_COLUMNS: list[tuple[str, str, str, str]] = [
    ("lessons", "id", "content_md", "text"),
    ("lesson_chunks", "id", "content", "text"),
    ("lesson_chunks", "id", "contextual_content", "text"),
    ("questions", "id", "content", "text"),
    ("questions", "id", "options", "jsonb"),
    ("questions", "id", "solution", "text"),
    ("comments", "id", "image_urls", "jsonb"),
    ("homeworks", "id", "attachment_key", "text"),
    ("homeworks", "id", "description", "text"),
    ("homework_submissions", "id", "object_key", "text"),
    ("homework_submissions", "id", "feedback", "text"),
    ("hackathons", "id", "description", "text"),
    ("hackathons", "id", "rules", "text"),
    ("hackathon_tasks", "id", "problem_description_md", "text"),
    ("hackathon_tasks", "id", "public_test_url", "text"),
    ("hackathon_tasks", "id", "private_test_url", "text"),
    ("hackathon_submissions", "id", "script_url", "text"),
    ("hackathon_submissions", "id", "model_url", "text"),
]


SINGLE_URL_COLUMNS: set[tuple[str, str]] = {
    ("homeworks", "attachment_key"),
    ("homework_submissions", "object_key"),
    ("hackathon_tasks", "public_test_url"),
    ("hackathon_tasks", "private_test_url"),
    ("hackathon_submissions", "script_url"),
    ("hackathon_submissions", "model_url"),
}


def _strip_trailing_delimiters(url: str) -> str:
    """Strip trailing punctuation/unmatched closing brackets from a free-text URL."""
    url = url.rstrip(".,;")
    while url:
        if url.endswith(")") and url.count(")") > url.count("("):
            url = url[:-1]
        elif url.endswith("]") and url.count("]") > url.count("["):
            url = url[:-1]
        else:
            break
    return url.rstrip(".,;")


def _extract_urls(
    val: str,
    url_pattern: re.Pattern[str],
    *,
    source_host: str,
    single_url_column: bool,
) -> list[str]:
    if single_url_column:
        stripped = val.strip()
        parsed = urlsplit(stripped)
        if (
            parsed.scheme in {"http", "https"}
            and parsed.netloc.lower() == source_host.lower()
        ):
            return [stripped]
    return [_strip_trailing_delimiters(raw) for raw in url_pattern.findall(val)]


def _extract_s3_ref(url: str, source_host: str) -> tuple[str, str] | None:
    parsed = urlsplit(url)
    if parsed.netloc.lower() != source_host.lower():
        return None
    parts = parsed.path.lstrip("/").split("/", 1)
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return None
    bucket = unquote(parts[0])
    key = unquote(parts[1])
    return bucket, key


def _list_bucket_sizes(client: Any, bucket: str) -> dict[str, int] | None:
    """Return {key: size} for a bucket using list_objects_v2, or None if denied."""
    sizes: dict[str, int] = {}
    try:
        paginator = client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=bucket):
            for item in page.get("Contents", []):
                sizes[item["Key"]] = int(item["Size"])
        return sizes
    except ClientError as exc:
        if exc.response["Error"]["Code"] in {"AccessDenied", "403", "NoSuchBucket"}:
            return None
        raise


def _copy_referenced_object(
    source_client: Any,
    target_client: Any,
    src_bucket: str,
    src_key: str,
    target_bucket: str,
    target_key: str,
    *,
    apply: bool,
    target_sizes: dict[str, int] | None = None,
    source_sizes: dict[str, int] | None = None,
) -> dict[str, Any]:
    if target_sizes is not None:
        if target_key in target_sizes:
            return {
                "source_bucket": src_bucket,
                "source_key": src_key,
                "target_key": target_key,
                "status": "verified_existing",
                "size": target_sizes[target_key],
            }
    else:
        existing = _head_or_missing(target_client, target_bucket, target_key)
        if existing is not None:
            return {
                "source_bucket": src_bucket,
                "source_key": src_key,
                "target_key": target_key,
                "status": "verified_existing",
                "size": existing.get("ContentLength", 0),
            }

    if not apply:
        if source_sizes is not None:
            if src_key in source_sizes:
                return {
                    "source_bucket": src_bucket,
                    "source_key": src_key,
                    "target_key": target_key,
                    "status": "planned",
                    "size": source_sizes[src_key],
                }
            return {
                "source_bucket": src_bucket,
                "source_key": src_key,
                "target_key": target_key,
                "status": "missing_source",
                "error": "NoSuchKey",
            }
        try:
            head = source_client.head_object(Bucket=src_bucket, Key=src_key)
            return {
                "source_bucket": src_bucket,
                "source_key": src_key,
                "target_key": target_key,
                "status": "planned",
                "size": head.get("ContentLength", 0),
            }
        except ClientError as exc:
            return {
                "source_bucket": src_bucket,
                "source_key": src_key,
                "target_key": target_key,
                "status": "missing_source",
                "error": exc.response["Error"]["Code"],
            }

    try:
        with tempfile.SpooledTemporaryFile(max_size=8 * 1024**2) as local:
            response = source_client.get_object(Bucket=src_bucket, Key=src_key)
            digest = hashlib.sha256()
            size = 0
            with response["Body"] as body:
                while chunk := body.read(1024 * 1024):
                    digest.update(chunk)
                    size += len(chunk)
                    local.write(chunk)
            local.seek(0)
            content_type = (
                response.get("ContentType")
                or mimetypes.guess_type(target_key)[0]
                or "application/octet-stream"
            )
            target_client.put_object(
                Bucket=target_bucket,
                Key=target_key,
                Body=local,
                ContentLength=size,
                ContentType=content_type,
                IfNoneMatch="*",
            )
            return {
                "source_bucket": src_bucket,
                "source_key": src_key,
                "target_key": target_key,
                "status": "copied",
                "size": size,
                "sha256": digest.hexdigest(),
            }
    except ClientError as exc:
        code = exc.response["Error"]["Code"]
        if code in {"404", "NoSuchKey", "NotFound"}:
            return {
                "source_bucket": src_bucket,
                "source_key": src_key,
                "target_key": target_key,
                "status": "missing_source",
                "error": code,
            }
        if code in {"412", "PreconditionFailed"}:
            return {
                "source_bucket": src_bucket,
                "source_key": src_key,
                "target_key": target_key,
                "status": "verified_existing",
            }
        return {
            "source_bucket": src_bucket,
            "source_key": src_key,
            "target_key": target_key,
            "status": "failed",
            "error": code,
        }


async def run_migration(
    source_env: Path,
    target_env: Path,
    *,
    apply: bool,
    workers: int = 16,
    report_path: Path | None = None,
) -> int:
    if workers < 1:
        raise ValueError("workers must be >= 1")
    source_settings = load_storage_settings(source_env)
    target_settings = load_storage_settings(target_env)

    env_values = dotenv_values(source_env)
    db_url = env_values.get("DATABASE_URL") or dotenv_values(ROOT / ".env").get(
        "DATABASE_URL"
    )
    if not db_url:
        raise ValueError("DATABASE_URL not found in env file")
    db_url = db_url.replace("postgresql+asyncpg://", "postgresql://")

    source_host = urlsplit(source_settings.s3_endpoint_url).netloc
    target_public_base = (
        target_settings.s3_public_endpoint_url or target_settings.s3_endpoint_url
    ).rstrip("/")
    target_bucket = target_settings.s3_bucket_name
    tiered = target_settings.s3_tiered_keys

    url_pattern = re.compile(
        rf"https?://{re.escape(source_host)}/[^\s\"'<>]+",
        re.IGNORECASE,
    )

    pool_size = max(32, workers * 2)
    source_client = make_client(source_settings, max_pool_connections=pool_size)
    target_client = make_client(target_settings, max_pool_connections=pool_size)
    conn = await asyncpg.connect(db_url, timeout=15)

    try:
        # 1. Discover all referenced URLs across target columns
        url_to_ref: dict[str, tuple[str, str]] = {}
        row_matches: list[tuple[str, str, str, str, Any, str]] = []

        for table, pk_col, col, dtype in TARGET_COLUMNS:
            col_expr = f'"{col}"::text' if dtype == "jsonb" else f'"{col}"'
            is_single_url = (table, col) in SINGLE_URL_COLUMNS
            rows = await conn.fetch(
                f'SELECT "{pk_col}" AS pk, {col_expr} AS val '
                f'FROM "{table}" WHERE {col_expr} LIKE $1',
                f"%{source_host}%",
            )
            for row in rows:
                val: str = row["val"] or ""
                found = _extract_urls(
                    val,
                    url_pattern,
                    source_host=source_host,
                    single_url_column=is_single_url,
                )
                if not found:
                    continue
                row_matches.append((table, pk_col, col, dtype, row["pk"], val))
                for clean_url in found:
                    ref = _extract_s3_ref(clean_url, source_host)
                    if ref is not None:
                        url_to_ref[clean_url] = ref

        # 2. Preload bucket listings to avoid thousands of sequential HEAD calls
        unique_refs = sorted(set(url_to_ref.values()))
        target_sizes = _list_bucket_sizes(target_client, target_bucket)
        source_sizes_by_bucket: dict[str, dict[str, int] | None] = {}
        for src_bucket in sorted({b for b, _ in unique_refs}):
            source_sizes_by_bucket[src_bucket] = _list_bucket_sizes(
                source_client, src_bucket
            )

        # 3. Copy/verify each unique (src_bucket, src_key) to target S3
        ref_records: dict[tuple[str, str], dict[str, Any]] = {}
        url_replacements: dict[str, str] = {}
        total_refs = len(unique_refs)
        started = time.monotonic()

        def _handle_ref(
            ref: tuple[str, str],
        ) -> tuple[tuple[str, str], dict[str, Any]]:
            src_bucket, src_key = ref
            target_key = storage_key(src_key, tiered=tiered)
            rec = _copy_referenced_object(
                source_client,
                target_client,
                src_bucket,
                src_key,
                target_bucket,
                target_key,
                apply=apply,
                target_sizes=target_sizes,
                source_sizes=source_sizes_by_bucket.get(src_bucket),
            )
            return ref, rec

        if workers == 1 or total_refs <= 1:
            for done, ref in enumerate(unique_refs, start=1):
                key_ref, rec = _handle_ref(ref)
                ref_records[key_ref] = rec
                if apply and (done % 100 == 0 or done == total_refs):
                    elapsed = max(time.monotonic() - started, 1e-6)
                    print(
                        f"Progress: {done}/{total_refs} ({done / elapsed:.1f} obj/s)",
                        flush=True,
                    )
        else:
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futures = [pool.submit(_handle_ref, ref) for ref in unique_refs]
                for done, future in enumerate(as_completed(futures), start=1):
                    key_ref, rec = future.result()
                    ref_records[key_ref] = rec
                    if apply and (done % 100 == 0 or done == total_refs):
                        elapsed = max(time.monotonic() - started, 1e-6)
                        print(
                            f"Progress: {done}/{total_refs} ({done / elapsed:.1f} obj/s)",
                            flush=True,
                        )

        for raw_url, (src_bucket, src_key) in url_to_ref.items():
            rec = ref_records[(src_bucket, src_key)]
            if rec["status"] in {"copied", "verified_existing", "planned"}:
                encoded_key = quote(rec["target_key"].lstrip("/"), safe="/")
                url_replacements[raw_url] = (
                    f"{target_public_base}/{target_bucket}/{encoded_key}"
                )

        # 3. Rewrite verified URLs in DB
        updated_counts: Counter[str] = Counter()
        if apply and url_replacements:
            # Replace longest URLs first to avoid partial prefix collisions
            sorted_urls = sorted(url_replacements.keys(), key=len, reverse=True)
            async with conn.transaction():
                for table, pk_col, col, dtype, pk_val, val in row_matches:
                    new_val = val
                    for old_url in sorted_urls:
                        if old_url in new_val:
                            new_val = new_val.replace(
                                old_url, url_replacements[old_url]
                            )
                    if new_val != val:
                        if dtype == "jsonb":
                            await conn.execute(
                                f'UPDATE "{table}" SET "{col}" = $1::jsonb WHERE "{pk_col}" = $2',
                                new_val,
                                pk_val,
                            )
                        else:
                            await conn.execute(
                                f'UPDATE "{table}" SET "{col}" = $1 WHERE "{pk_col}" = $2',
                                new_val,
                                pk_val,
                            )
                        updated_counts[f"{table}.{col}"] += 1

        status_counts = dict(Counter(r["status"] for r in ref_records.values()))
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        out_path = (
            report_path or ROOT / "output" / "s3-migration" / f"db-urls-{stamp}.json"
        )
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps(
                {
                    "applied": apply,
                    "source_host": source_host,
                    "target_base": f"{target_public_base}/{target_bucket}",
                    "tiered_keys": tiered,
                    "unique_objects": len(ref_records),
                    "object_status_counts": status_counts,
                    "db_rows_matched": len(row_matches),
                    "db_rows_updated": dict(updated_counts),
                    "records": list(ref_records.values()),
                    "finished_at": datetime.now(UTC).isoformat(),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        print(f"Unique referenced objects: {len(ref_records)}")
        print(f"Object status counts: {status_counts}")
        print(f"DB rows matched: {len(row_matches)}")
        if apply:
            print(f"DB rows updated: {dict(updated_counts)}")
        print(f"Report: {out_path}")
        return 0 if status_counts.get("failed", 0) == 0 else 1
    finally:
        await conn.close()
        source_client.close()
        target_client.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-env", type=Path, default=ROOT / ".env.s3-source.local"
    )
    parser.add_argument(
        "--target-env", type=Path, default=ROOT / ".env.s3-target.local"
    )
    parser.add_argument(
        "--apply", action="store_true", help="Copy objects and rewrite DB URLs"
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=16,
        help="Number of parallel copy/check workers (default: 16)",
    )
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be >= 1")
    return asyncio.run(
        run_migration(
            args.source_env,
            args.target_env,
            apply=args.apply,
            workers=args.workers,
            report_path=args.report,
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
