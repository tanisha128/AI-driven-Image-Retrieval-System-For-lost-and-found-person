from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageOps

from src.models.models import MODELS, ensure_model_file
from src.validator import ImageValidationResult, validation_error, validate_and_prepare_image

DEFAULT_MODEL_NAME = "face_detection_yunet_2023mar.onnx"
SCORE_THRESHOLD = 0.65
NMS_THRESHOLD = 0.3
TOP_K = 5000


@dataclass(slots=True)
class DetectedFace:
    bbox: tuple[float, float, float, float]
    landmarks: tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]]
    confidence: float


@dataclass(slots=True)
class FaceDetectionResult:
    filename: str
    image_width: int
    image_height: int
    model_path: str
    score_threshold: float
    nms_threshold: float
    top_k: int
    faces: list[DetectedFace]
    best_face: DetectedFace | None


def detect_faces_from_raw(raw: bytes, filename: str, model_path: str | None = None) -> FaceDetectionResult:
    validation_result = validate_and_prepare_image(raw, filename)
    img_bgr = decode_oriented_bgr(raw)
    detector = create_detector(model_path or default_model_path(), validation_result.width, validation_result.height)
    _, faces = detector.detect(img_bgr)
    parsed_faces = parse_faces(faces)
    best_face = max(parsed_faces, key=lambda face: face.confidence) if parsed_faces else None
    return FaceDetectionResult(
        filename=validation_result.filename,
        image_width=validation_result.width,
        image_height=validation_result.height,
        model_path=str(model_path or default_model_path()),
        score_threshold=SCORE_THRESHOLD,
        nms_threshold=NMS_THRESHOLD,
        top_k=TOP_K,
        faces=parsed_faces,
        best_face=best_face,
    )


def build_success_response(result: FaceDetectionResult) -> dict[str, Any]:
    return {
        "ok": True,
        "file": {
            "filename": result.filename,
            "width": result.image_width,
            "height": result.image_height,
        },
        "model": {
            "path": result.model_path,
            "name": DEFAULT_MODEL_NAME,
            "score_threshold": result.score_threshold,
            "nms_threshold": result.nms_threshold,
            "top_k": result.top_k,
        },
        "faces_count": len(result.faces),
        "faces": [face_to_dict(face) for face in result.faces],
        "best_face": face_to_dict(result.best_face) if result.best_face else None,
    }


def default_model_path() -> str:
    return str(ensure_model_file(DEFAULT_MODEL_NAME, Path(__file__).parent))


def model_url(model_name: str) -> str:
    try:
        return MODELS[model_name]
    except KeyError as exc:
        raise validation_error("MODEL_NOT_REGISTERED", "Requested model is not registered", {"model_name": model_name}) from exc


def decode_oriented_bgr(raw: bytes) -> np.ndarray:
    image_bgr = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if image_bgr is None:
        raise validation_error("CORRUPT_IMAGE", "Image could not be decoded by OpenCV", {})

    image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    pil_image = Image.fromarray(image_rgb)
    pil_image = ImageOps.exif_transpose(pil_image)
    return cv2.cvtColor(np.asarray(pil_image), cv2.COLOR_RGB2BGR)


def create_detector(model_path: str, width: int, height: int):
    if not hasattr(cv2, "FaceDetectorYN"):
        raise validation_error(
            "YUNET_UNAVAILABLE",
            "This OpenCV build does not include FaceDetectorYN; install opencv-contrib-python-headless",
            {"model_path": model_path},
        )

    model_file = ensure_model_file(Path(model_path).name, Path(model_path).parent)

    detector = cv2.FaceDetectorYN.create(
        model=str(model_file),
        config="",
        input_size=(width, height),
        score_threshold=SCORE_THRESHOLD,
        nms_threshold=NMS_THRESHOLD,
        top_k=TOP_K,
    )
    detector.setInputSize((width, height))
    return detector


def parse_faces(faces: Any) -> list[DetectedFace]:
    if faces is None:
        return []

    face_array = np.asarray(faces, dtype=np.float32)
    if face_array.size == 0:
        return []

    face_array = face_array.reshape(-1, 15)
    parsed: list[DetectedFace] = []
    for face in face_array:
        bbox = (float(face[0]), float(face[1]), float(face[2]), float(face[3]))
        landmarks = (
            (float(face[4]), float(face[5])),
            (float(face[6]), float(face[7])),
            (float(face[8]), float(face[9])),
            (float(face[10]), float(face[11])),
            (float(face[12]), float(face[13])),
        )
        parsed.append(DetectedFace(bbox=bbox, landmarks=landmarks, confidence=float(face[14])))
    return parsed


def face_to_dict(face: DetectedFace | None) -> dict[str, Any] | None:
    if face is None:
        return None
    return {
        "bbox": {"x": face.bbox[0], "y": face.bbox[1], "width": face.bbox[2], "height": face.bbox[3]},
        "landmarks": [
            {"x": point[0], "y": point[1]} for point in face.landmarks
        ],
        "confidence": round(float(face.confidence), 2),
    }
