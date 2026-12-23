import hashlib
import io
from argparse import Namespace
from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import ClientError

from core.config.s3 import S3Settings
from core.storage import minio_client as client_module
from core.storage.interface import StorageObjectTooLargeError
from core.storage.keys import storage_key
from core.storage.migration import migrate_bucket
from core.storage.transfer import copy_object_to_stream
from modules.hackathon.infrastructure.adapters import (
    minio_artifact_store as artifact_module,
)
from scripts import minio_upload as upload_script
from scripts.migrate_s3 import load_storage_settings


class MemoryStore:
    def __init__(self, objects=None):
        self.objects = dict(objects or {})
        self.writes = 0
        self.attributes = {}

    def head_bucket(self, **kwargs):
        return {}

    def get_paginator(self, operation):
        assert operation == "list_objects_v2"
        return self

    def paginate(self, **kwargs):
        yield {
            "Contents": [
                {
                    "Key": key,
                    "Size": len(data),
                    "ETag": hashlib.sha256(data).hexdigest(),
                }
                for key, data in self.objects.items()
            ]
        }

    def head_object(self, *, Bucket, Key):
        if Key not in self.objects:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "HeadObject")
        data = self.objects[Key]
        return {"ContentLength": len(data), "ETag": hashlib.sha256(data).hexdigest()}

    def get_object(self, *, Bucket, Key, IfMatch):
        data = self.objects[Key]
        assert IfMatch == hashlib.sha256(data).hexdigest()
        return {
            "Body": io.BytesIO(data),
            "ContentType": "application/octet-stream",
            "Metadata": {"owner": "quiz"},
        }

    def put_object(self, *, Bucket, Key, Body, IfNoneMatch, **kwargs):
        assert IfNoneMatch == "*"
        if Key in self.objects:
            raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "PutObject")
        self.writes += 1
        self.objects[Key] = Body.read()
        self.attributes[Key] = kwargs
        return self.head_object(Bucket=Bucket, Key=Key)


def run(source, target, apply=True):
    return migrate_bucket(
        source, target, source_bucket="hackathon", target_bucket="lms-dev", apply=apply
    )


@pytest.mark.parametrize(
    "key,expected",
    [
        ("homeworks/a.zip", "hdd/homeworks/a.zip"),
        ("datasets/train.csv", "hdd/datasets/train.csv"),
        ("uploads/IMAGE.PNG", "ssd/uploads/IMAGE.PNG"),
        ("uploads/photo.webp", "ssd/uploads/photo.webp"),
        ("ssd/uploads/already.png", "ssd/uploads/already.png"),
        ("hdd/docs/readme.pdf", "hdd/docs/readme.pdf"),
    ],
)
def test_tiered_keys_are_stable(key, expected):
    assert storage_key(key, tiered=True) == expected
    assert storage_key(expected, tiered=True) == expected
    assert storage_key(key, tiered=False) == key


def test_dry_run_never_writes_objects():
    source = MemoryStore({"homeworks/a.zip": b"archive"})
    target = MemoryStore()
    report = run(source, target, apply=False)
    assert report.records[0].target_key == "hdd/homeworks/a.zip"
    assert report.records[0].status == "planned"
    assert not report.complete
    assert target.objects == {}
    assert source.writes == target.writes == 0


def test_copy_preserves_source_metadata_and_verifies_actual_bytes():
    source = MemoryStore({"homeworks/a.zip": b"archive", "uploads/a.png": b"image"})
    target = MemoryStore()
    report = run(source, target)
    assert report.complete
    assert source.objects == {"homeworks/a.zip": b"archive", "uploads/a.png": b"image"}
    assert source.writes == 0
    assert target.objects == {
        "hdd/homeworks/a.zip": b"archive",
        "ssd/uploads/a.png": b"image",
    }
    assert target.attributes["hdd/homeworks/a.zip"]["Metadata"] == {"owner": "quiz"}
    assert all(
        row.sha256 == hashlib.sha256(source.objects[row.source_key]).hexdigest()
        for row in report.records
    )


def test_retry_verifies_existing_objects_without_uploading_again():
    source = MemoryStore({"homeworks/a.zip": b"archive"})
    target = MemoryStore()
    assert run(source, target).complete
    report = run(source, target)
    assert report.complete
    assert report.records[0].status == "verified_existing"
    assert target.writes == 1


def test_transient_edge_head_is_retried_without_treating_403_as_missing():
    source = MemoryStore({"homeworks/a.zip": b"archive"})
    target = MemoryStore({"hdd/homeworks/a.zip": b"archive"})
    head = target.head_object(Bucket="lms-dev", Key="hdd/homeworks/a.zip")
    edge_error = ClientError(
        {
            "Error": {"Code": "403"},
            "ResponseMetadata": {"HTTPHeaders": {"server": "cloudflare"}},
        },
        "HeadObject",
    )
    target.head_object = Mock(side_effect=[edge_error, head])
    with patch("core.storage.migration.time.sleep"):
        report = run(source, target)
    assert report.complete
    assert target.writes == 0


def test_access_denied_is_not_treated_as_a_missing_destination():
    source = MemoryStore({"homeworks/a.zip": b"archive"})
    target = MemoryStore()
    target.head_object = Mock(
        side_effect=ClientError({"Error": {"Code": "AccessDenied"}}, "HeadObject")
    )
    report = run(source, target)
    assert not report.complete
    assert target.writes == 0
    assert "target_head: AccessDenied" in report.records[0].error


def test_equal_size_conflict_is_detected_by_content_without_overwriting():
    source = MemoryStore({"homeworks/a.zip": b"new"})
    target = MemoryStore({"hdd/homeworks/a.zip": b"old"})
    report = run(source, target)
    assert not report.complete
    assert report.records[0].status == "failed"
    assert "checksum" in report.records[0].error
    assert target.objects["hdd/homeworks/a.zip"] == b"old"
    assert target.writes == 0


def test_mapping_collision_fails_before_any_copy():
    source = MemoryStore({"homeworks/a.zip": b"one", "hdd/homeworks/a.zip": b"two"})
    target = MemoryStore()
    with pytest.raises(ValueError, match="same destination"):
        run(source, target)
    assert target.writes == 0


def test_changing_source_inventory_prevents_success():
    source = MemoryStore({"homeworks/a.zip": b"archive"})
    target = MemoryStore()
    paginate = source.paginate
    calls = 0

    def changing_snapshot(**kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            source.objects["homeworks/new.zip"] = b"arrived while copying"
        yield from paginate(**kwargs)

    source.paginate = changing_snapshot
    report = run(source, target)
    assert not report.source_unchanged
    assert not report.complete


def tiered_settings():
    return S3Settings(
        _env_file=None,
        S3_ENDPOINT="https://s3.test",
        S3_PUBLIC_ENDPOINT="https://s3.test",
        S3_ACCESS_KEY="test-access",
        S3_SECRET_KEY="test-secret",
        S3_BUCKET_NAME="lms-dev",
        s3_tiered_keys=True,
        s3_request_checksum_calculation="when_required",
        s3_response_checksum_validation="when_required",
    )


def test_migration_reads_uppercase_env_flags_and_legacy_source_names(tmp_path):
    target = tmp_path / "target.env"
    target.write_text(
        "S3_ENDPOINT=https://s3.test\nS3_ACCESS_KEY=access\nS3_SECRET_KEY=secret\n"
        "S3_BUCKET_NAME=lms-dev\nS3_REGION=ap-southeast-1\nS3_TIERED_KEYS=true\n",
        encoding="utf-8",
    )
    settings = load_storage_settings(target)
    assert settings.s3_tiered_keys is True
    assert settings.s3_region == "ap-southeast-1"
    assert settings.s3_bucket_name == "lms-dev"
    source = tmp_path / "source.env"
    source.write_text(
        "MINIO_ENDPOINT=old.test:9000\nMINIO_ACCESS_KEY=access\n"
        "MINIO_SECRET_KEY=secret\nMINIO_BUCKET_NAME=source\nMINIO_SECURE=false\n",
        encoding="utf-8",
    )
    settings = load_storage_settings(source)
    assert settings.s3_bucket_name == "source"
    assert settings.s3_endpoint_url == "http://old.test:9000"


def test_api_storage_routes_existing_database_keys_consistently():
    config = tiered_settings()
    sdk = Mock()
    body = Mock()
    body.iter_chunks.return_value = iter([b"download"])
    sdk.get_object.return_value = {"Body": body, "ContentLength": 8}
    with (
        patch.object(client_module, "s3_settings", config),
        patch.object(client_module.boto3, "client", return_value=sdk) as factory,
    ):
        client = client_module.MinioClient()
        assert (
            factory.call_args.kwargs["config"].request_checksum_calculation
            == "when_required"
        )
        assert (
            factory.call_args.kwargs["config"].response_checksum_validation
            == "when_required"
        )
        data = io.BytesIO(b"data")
        client.upload_fileobj(data, "lms-dev", "homeworks/a.zip")
        sdk.upload_fileobj.assert_called_once_with(
            data, "lms-dev", "hdd/homeworks/a.zip"
        )
        downloaded = io.BytesIO()
        client.download_fileobj("lms-dev", "homeworks/a.zip", downloaded)
        assert downloaded.getvalue() == b"download"
        sdk.get_object.assert_called_once_with(
            Bucket="lms-dev", Key="hdd/homeworks/a.zip"
        )
        client.generate_presigned_download_url("lms-dev", "homeworks/a.zip")
        assert (
            sdk.generate_presigned_url.call_args.kwargs["Params"]["Key"]
            == "hdd/homeworks/a.zip"
        )
        client.generate_presigned_upload_url("lms-dev", "uploads/a.png", "image/png")
        assert (
            sdk.generate_presigned_url.call_args.kwargs["Params"]["Key"]
            == "ssd/uploads/a.png"
        )
        assert (
            client.get_object_url("lms-dev", "uploads/a.png")
            == "https://s3.test/lms-dev/ssd/uploads/a.png"
        )
        client.delete_object("lms-dev", "ssd/uploads/a.png")
        sdk.delete_object.assert_called_once_with(
            Bucket="lms-dev", Key="ssd/uploads/a.png"
        )


def test_worker_uses_the_same_physical_keys_as_the_api():
    sdk = Mock()
    with (
        patch.object(artifact_module, "s3_settings", tiered_settings()),
        patch.object(artifact_module.boto3, "client", return_value=sdk),
    ):
        store = artifact_module.MinioArtifactStore()
        assert (
            store.object_key_from_reference("hackathons/task/predict.py")
            == "hdd/hackathons/task/predict.py"
        )
        assert (
            store.object_key_from_reference(
                "https://s3.test/lms-dev/hdd/hackathons/task/predict.py"
            )
            == "hdd/hackathons/task/predict.py"
        )
        url = store.upload_file("local.csv", "hackathons/task/predict.csv")
        assert url == "https://s3.test/lms-dev/hdd/hackathons/task/predict.csv"
        assert (
            sdk.upload_file.call_args.kwargs["Key"] == "hdd/hackathons/task/predict.csv"
        )


@pytest.mark.parametrize(
    ("logical_key", "physical_key"),
    [
        ("hackathons/demo/data.csv", "hdd/hackathons/demo/data.csv"),
        ("uploads/photo.png", "ssd/uploads/photo.png"),
        ("hdd/hackathons/demo/data.csv", "hdd/hackathons/demo/data.csv"),
    ],
)
def test_manual_upload_script_uses_the_same_tiers_as_application(
    tmp_path, logical_key, physical_key
):
    source = tmp_path / "data.csv"
    source.write_bytes(b"id,label\n1,0\n")
    sdk = Mock()
    body = Mock()
    sdk.get_object.return_value = {
        "ContentLength": source.stat().st_size,
        "Body": body,
    }
    with (
        patch.object(upload_script, "s3_settings", tiered_settings()),
        patch.object(upload_script.boto3, "client", return_value=sdk),
        patch.object(
            upload_script,
            "parse_args",
            return_value=Namespace(file_path=str(source), object_key=logical_key),
        ),
    ):
        upload_script.main()
    assert sdk.upload_file.call_args.args[1:] == ("lms-dev", physical_key)
    sdk.get_object.assert_called_once_with(Bucket="lms-dev", Key=physical_key)
    sdk.head_object.assert_not_called()
    body.close.assert_called_once()


@pytest.mark.parametrize(
    ("reported_size", "chunks", "limit", "error"),
    [
        (10, [b"abc"], 5, StorageObjectTooLargeError),
        (None, [b"abc", b"def"], 5, StorageObjectTooLargeError),
        (10, [b"abc"], None, OSError),
    ],
)
def test_streaming_read_rejects_oversized_or_incomplete_objects(
    reported_size, chunks, limit, error
):
    sdk = Mock()
    body = Mock()
    body.iter_chunks.return_value = iter(chunks)
    sdk.get_object.return_value = {"Body": body, "ContentLength": reported_size}
    with pytest.raises(error):
        copy_object_to_stream(sdk, "bucket", "key", io.BytesIO(), max_bytes=limit)
    body.close.assert_called_once()
    sdk.head_object.assert_not_called()
