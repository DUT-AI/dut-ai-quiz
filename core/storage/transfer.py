"""Streaming S3 reads for gateways supporting the standard GetObject API."""

from typing import Any, Protocol

from core.storage.interface import StorageObjectTooLargeError


class WritableBytes(Protocol):
    def write(self, data: bytes, /) -> int: ...


def copy_object_to_stream(
    client: Any,
    bucket: str,
    key: str,
    output: WritableBytes,
    *,
    max_bytes: int | None = None,
) -> int:
    """Use one authenticated GET and bounded chunks, without transfer-manager HEADs."""
    response = client.get_object(Bucket=bucket, Key=key)
    total = 0
    try:
        expected_size = response.get("ContentLength")
        if (
            max_bytes is not None
            and expected_size is not None
            and expected_size > max_bytes
        ):
            raise StorageObjectTooLargeError("Object exceeds the read limit")
        for chunk in response["Body"].iter_chunks(chunk_size=64 * 1024):
            total += len(chunk)
            if max_bytes is not None and total > max_bytes:
                raise StorageObjectTooLargeError("Object exceeds the read limit")
            if output.write(chunk) != len(chunk):
                raise OSError("Incomplete write while downloading a storage object")
        if expected_size is not None and total != expected_size:
            raise OSError("Incomplete storage response")
        return total
    finally:
        response["Body"].close()
