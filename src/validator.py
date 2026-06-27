from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from fastapi import HTTPException
from pydantic import BaseModel, Field
from PIL import Image, ImageOps

MAX_FILE_SIZE = 10 * 1024 * 1024
THUMB_SIZE = 150
MEDIUM_SIZE = 400
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


class Base64UploadRequest(BaseModel):
    filename: str = Field(default="image.jpg")
    image_base64: str


@dataclass(slots=True)
class ImageValidationResult:
    filename: str
    format: str
    width: int
    height: int
    thumb_size: tuple[int, int]
    medium_size: tuple[int, int]
    original_mode: str


def validate_and_prepare_image(raw: bytes, filename: str) -> ImageValidationResult:
    normalized_ext = get_extension(filename)
    if normalized_ext not in ALLOWED_EXTENSIONS:
        raise validation_error(
            "INVALID_FILE_TYPE",
            "Accepted formats are jpg, png, and webp",
            {"filename": filename, "extension": normalized_ext or None},
        )

    if len(raw) > MAX_FILE_SIZE:
        raise validation_error(
            "FILE_TOO_LARGE",
            "File size must be 10 MB or less",
            {"filename": filename, "size_bytes": len(raw), "max_bytes": MAX_FILE_SIZE},
        )

    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise validation_error(
            "CORRUPT_IMAGE",
            "Image could not be decoded by OpenCV",
            {"filename": filename},
        )

    height, width = image.shape[:2]

    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    pil_image = Image.fromarray(image_rgb)
    pil_image = ImageOps.exif_transpose(pil_image)

    thumb_size = resized_size(pil_image.size, THUMB_SIZE)
    medium_size = resized_size(pil_image.size, MEDIUM_SIZE)

    return ImageValidationResult(
        filename=filename,
        format=normalized_ext,
        width=pil_image.size[0],
        height=pil_image.size[1],
        thumb_size=thumb_size,
        medium_size=medium_size,
        original_mode=pil_image.mode,
    )


def build_success_response(result: ImageValidationResult) -> dict[str, Any]:
    return {
        "ok": True,
        "file": {
            "filename": result.filename,
            "format": result.format,
            "width": result.width,
            "height": result.height,
            "mode": result.original_mode,
        },
        "variants": {
            "thumb": {"max_side": THUMB_SIZE, "size": list(result.thumb_size)},
            "medium": {"max_side": MEDIUM_SIZE, "size": list(result.medium_size)},
        },
        "storage": {"backend": "minio/s3", "status": "deferred until validation passes"},
    }


def resized_size(size: tuple[int, int], max_side: int) -> tuple[int, int]:
    width, height = size
    if width <= max_side and height <= max_side:
        return width, height
    if width >= height:
        ratio = max_side / float(width)
    else:
        ratio = max_side / float(height)
    return max(1, round(width * ratio)), max(1, round(height * ratio))


def get_extension(filename: str) -> str:
    suffix = Path(filename).suffix.lower().lstrip(".")
    if suffix == "jpeg":
        return "jpg"
    return suffix


def validation_error(code: str, message: str, details: dict[str, Any]) -> HTTPException:
    return HTTPException(status_code=400, detail={"code": code, "message": message, "details": details})


def decode_base64_payload(value: str) -> bytes:
    if "," in value and value.strip().lower().startswith("data:"):
        value = value.split(",", 1)[1]
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise validation_error("INVALID_BASE64", "Base64 payload is invalid", {}) from exc
