from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from src.face_detector import yunet
from src.models.models import ensure_model_file
from src.validator import validation_error

DEFAULT_MODEL_NAME = "face_recognition_sface_2021dec.onnx"
FEATURE_SIZE = 128


@dataclass(slots=True)
class RecognizedFace:
    bbox: tuple[float, float, float, float]
    confidence: float
    landmarks: tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float]]
    feature: list[float]


@dataclass(slots=True)
class FaceRecognitionResult:
    filename: str
    image_width: int
    image_height: int
    model_path: str
    yunet_model_path: str
    faces: list[RecognizedFace]
    best_face: RecognizedFace | None


def recognize_face_from_raw(raw: bytes, filename: str, model_path: str | None = None, yunet_path: str | None = None) -> FaceRecognitionResult:
    validation_result = yunet.validate_and_prepare_image(raw, filename)
    img_bgr = decode_image_bgr(raw)
    yunet_detector = yunet.create_detector(yunet_path or default_yunet_path(), validation_result.width, validation_result.height)
    _, faces = yunet_detector.detect(img_bgr)
    parsed_faces = yunet.parse_faces(faces)
    if not parsed_faces:
        return FaceRecognitionResult(
            filename=validation_result.filename,
            image_width=validation_result.width,
            image_height=validation_result.height,
            model_path=str(model_path or default_sface_path()),
            yunet_model_path=str(yunet_path or default_yunet_path()),
            faces=[],
            best_face=None,
        )

    recognizer = create_recognizer(model_path or default_sface_path())
    recognized_faces = []
    for face in parsed_faces:
        aligned = recognizer.alignCrop(img_bgr, face_to_cvface(face))
        out = recognizer.feature(aligned)
        # OpenCV FaceRecognizerSF.feature may return either a single array
        # or a tuple (status, feature). Handle both signatures.
        if isinstance(out, tuple) or (hasattr(out, "__len__") and len(out) == 2):
            _, feature = out
        else:
            feature = out
        recognized_faces.append(
            RecognizedFace(
                bbox=face.bbox,
                confidence=face.confidence,
                landmarks=face.landmarks,
                feature=feature.flatten().astype(float).tolist(),
            )
        )

    best_face = max(recognized_faces, key=lambda item: item.confidence) if recognized_faces else None
    return FaceRecognitionResult(
        filename=validation_result.filename,
        image_width=validation_result.width,
        image_height=validation_result.height,
        model_path=str(model_path or default_sface_path()),
        yunet_model_path=str(yunet_path or default_yunet_path()),
        faces=recognized_faces,
        best_face=best_face,
    )


def build_success_response(result: FaceRecognitionResult) -> dict[str, Any]:
    return {
        "ok": True,
        "file": {
            "filename": result.filename,
            "width": result.image_width,
            "height": result.image_height,
        },
        "models": {
            "yunet": result.yunet_model_path,
            "sface": result.model_path,
        },
        "faces_count": len(result.faces),
        "faces": [recognized_face_to_dict(face) for face in result.faces],
        "best_face": recognized_face_to_dict(result.best_face) if result.best_face else None,
    }


def default_sface_path() -> str:
    return str(ensure_model_file(DEFAULT_MODEL_NAME, Path(__file__).parent))


def default_yunet_path() -> str:
    return str(ensure_model_file(yunet.DEFAULT_MODEL_NAME, Path(__file__).parent.parent / "face_detector"))


def create_recognizer(model_path: str):
    if not hasattr(cv2, "FaceRecognizerSF"):
        raise validation_error(
            "SFACE_UNAVAILABLE",
            "This OpenCV build does not include FaceRecognizerSF; install opencv-contrib-python-headless",
            {"model_path": model_path},
        )

    model_file = ensure_model_file(Path(model_path).name, Path(model_path).parent)
    return cv2.FaceRecognizerSF.create(str(model_file), "")


def decode_image_bgr(raw: bytes) -> np.ndarray:
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise validation_error("CORRUPT_IMAGE", "Image could not be decoded by OpenCV", {})
    return image


def face_to_cvface(face: yunet.DetectedFace):
    return np.array(
        [
            face.bbox[0],
            face.bbox[1],
            face.bbox[2],
            face.bbox[3],
            face.landmarks[0][0],
            face.landmarks[0][1],
            face.landmarks[1][0],
            face.landmarks[1][1],
            face.landmarks[2][0],
            face.landmarks[2][1],
            face.landmarks[3][0],
            face.landmarks[3][1],
            face.landmarks[4][0],
            face.landmarks[4][1],
            face.confidence,
        ],
        dtype=np.float32,
    )


def recognized_face_to_dict(face: RecognizedFace | None) -> dict[str, Any] | None:
    if face is None:
        return None
    return {
        "bbox": {"x": face.bbox[0], "y": face.bbox[1], "width": face.bbox[2], "height": face.bbox[3]},
        "landmarks": [
            {"x": point[0], "y": point[1]} for point in face.landmarks
        ],
        "confidence": round(float(face.confidence), 2),
        "feature_size": len(face.feature),
        "feature": face.feature,
    }