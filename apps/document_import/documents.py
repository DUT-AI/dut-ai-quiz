import os
from pathlib import Path

INPUT_DIR = Path(os.getenv("DOCUMENT_INPUT_DIR", "/documents")).resolve()
MAX_BYTES = 10 * 1024 * 1024
MIME_TYPES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}
