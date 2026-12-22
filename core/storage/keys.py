import mimetypes
from pathlib import PurePosixPath

_IMAGE_SUFFIXES = {
    ".apng",
    ".avif",
    ".bmp",
    ".gif",
    ".ico",
    ".jpeg",
    ".jpg",
    ".png",
    ".svg",
    ".tif",
    ".tiff",
    ".webp",
}


def storage_key(key: str, *, tiered: bool) -> str:
    """Map a logical key to its physical tier, preserving explicit tier prefixes."""
    if not tiered:
        return key
    key = key.lstrip("/")
    if not key:
        raise ValueError("Object key must not be empty")
    if key.startswith(("ssd/", "hdd/")):
        return key
    tier = "ssd" if PurePosixPath(key).suffix.lower() in _IMAGE_SUFFIXES else "hdd"
    return f"{tier}/{key}"


def image_content_type(key: str) -> str | None:
    if PurePosixPath(key).suffix.lower() not in _IMAGE_SUFFIXES:
        return None
    return mimetypes.guess_type(key)[0] or "image/png"


def is_upload_image(key: str) -> bool:
    """Only uploaded media can use the image reader; private archives cannot."""
    return (
        key.startswith(("uploads/", "ssd/uploads/"))
        and "\\" not in key
        and ".." not in PurePosixPath(key).parts
        and image_content_type(key) is not None
    )
