"""Secure image validation and storage helpers."""

import hashlib
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

ALLOWED = {
    "image/jpeg": (b"\xff\xd8\xff", ".jpg"),
    "image/png": (b"\x89PNG\r\n\x1a\n", ".png"),
    "image/webp": (b"RIFF", ".webp"),
}


async def store_image(upload: UploadFile, root: Path, max_bytes: int) -> tuple[Path, str, int]:
    if upload.content_type not in ALLOWED:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Only JPEG, PNG, and WebP images are accepted")
    data = await upload.read(max_bytes + 1)
    await upload.close()
    if not data:
        raise HTTPException(422, "Uploaded image is empty")
    if len(data) > max_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Uploaded image exceeds configured size limit")
    signature, extension = ALLOWED[upload.content_type]
    valid = data.startswith(signature)
    if upload.content_type == "image/webp":
        valid = valid and len(data) >= 12 and data[8:12] == b"WEBP"
    if not valid:
        raise HTTPException(422, "File signature does not match the declared image type")
    root.mkdir(parents=True, exist_ok=True)
    destination = root / f"{uuid4().hex}{extension}"
    destination.write_bytes(data)
    return destination, hashlib.sha256(data).hexdigest(), len(data)
