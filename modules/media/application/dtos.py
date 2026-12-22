from dataclasses import dataclass

from pydantic import BaseModel


class PresignUploadOutDTO(BaseModel):
    presigned_url: str
    key: str
    public_url: str


@dataclass(frozen=True)
class ImageContentDTO:
    content: bytes
    content_type: str
