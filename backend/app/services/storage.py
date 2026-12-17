"""Safe image validation and storage. Client filenames/paths are never trusted."""
import uuid

import cv2
import numpy as np
from fastapi import HTTPException, UploadFile

from app.core.config import settings

ALLOWED_EXT = {".jpg", ".jpeg", ".png"}
ALLOWED_MIME = {"image/jpeg", "image/png", "image/jpg"}
MAX_SIDE = 8000


def api_error(status: int, code: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "message": message})


async def read_image(file: UploadFile) -> np.ndarray:
    """Validate type, size and content; return a decoded BGR image."""
    name = (file.filename or "").lower()
    if not any(name.endswith(e) for e in ALLOWED_EXT) or (file.content_type or "") not in ALLOWED_MIME:
        raise api_error(415, "invalid_file_type", "Only JPG, JPEG and PNG images are accepted.")
    limit = settings.MAX_UPLOAD_MB * 1024 * 1024
    data = await file.read(limit + 1)
    if len(data) == 0:
        raise api_error(400, "empty_file", "The uploaded file is empty.")
    if len(data) > limit:
        raise api_error(413, "file_too_large", f"Image exceeds the {settings.MAX_UPLOAD_MB} MB limit.")
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise api_error(400, "corrupted_image", "The file could not be read as a valid image.")
    h, w = img.shape[:2]
    if max(h, w) > MAX_SIDE or min(h, w) < 32:
        raise api_error(400, "bad_dimensions", "Image dimensions are outside the supported range.")
    return img


def save_image(img: np.ndarray, subdir: str) -> str:
    """Re-encode as JPEG under a random name. Returns a path relative to the upload dir (posix)."""
    folder = settings.upload_path / subdir
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    ok = cv2.imwrite(str(folder / name), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
    if not ok:
        raise api_error(500, "storage_error", "Could not store the image.")
    return f"{subdir}/{name}"


def public_url(rel_path: str | None) -> str | None:
    return f"/uploads/{rel_path}" if rel_path else None
