from __future__ import annotations

import base64
import io

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from src.app import app
from src.face_detector import yunet
from src.face_recognition import sface

client = TestClient(app)


def make_image_bytes(width: int = 256, height: int = 256, fmt: str = "PNG") -> bytes:
    image = Image.new("RGB", (width, height), color=(120, 40, 200))
    buffer = io.BytesIO()
    image.save(buffer, format=fmt)
    return buffer.getvalue()


def make_webp_bytes(width: int = 256, height: int = 256) -> bytes:
    image = Image.new("RGB", (width, height), color=(20, 220, 80))
    buffer = io.BytesIO()
    image.save(buffer, format="WEBP")
    return buffer.getvalue()


def make_jpeg_bytes(width: int = 256, height: int = 256) -> bytes:
    image = Image.new("RGB", (width, height), color=(200, 120, 20))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "services" in data  # health response now includes services dict


def test_multipart_accepts_png() -> None:
    raw = make_image_bytes()
    response = client.post(
        "/upload/multipart",
        files={"file": ("sample.png", raw, "image/png")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["file"]["format"] == "png"
    assert payload["file"]["width"] >= 200
    assert payload["file"]["height"] >= 200
    assert payload["variants"]["thumb"]["max_side"] == 150
    assert payload["variants"]["medium"]["max_side"] == 400


def test_base64_accepts_webp() -> None:
    raw = make_webp_bytes()
    encoded = base64.b64encode(raw).decode("ascii")
    response = client.post(
        "/upload/base64",
        json={"filename": "sample.webp", "image_base64": encoded},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["file"]["format"] == "webp"


def test_rejects_bad_extension() -> None:
    raw = make_image_bytes()
    response = client.post(
        "/upload/multipart",
        files={"file": ("sample.gif", raw, "image/gif")},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_FILE_TYPE"


def test_rejects_too_large_file() -> None:
    raw = make_image_bytes()
    raw = raw + b"\x00" * (10 * 1024 * 1024 - len(raw) + 1)
    response = client.post(
        "/upload/multipart",
        files={"file": ("sample.png", raw, "image/png")},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_rejects_corrupt_image() -> None:
    response = client.post(
        "/upload/multipart",
        files={"file": ("sample.png", b"not-an-image", "image/png")},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "CORRUPT_IMAGE"


def test_rejects_small_image() -> None:
    raw = make_image_bytes(width=120, height=180)
    response = client.post(
        "/upload/multipart",
        files={"file": ("sample.png", raw, "image/png")},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "IMAGE_TOO_SMALL"


def test_exif_orient_is_applied() -> None:
    image = Image.new("RGB", (300, 220), color=(30, 60, 90))
    exif = image.getexif()
    exif[274] = 6
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", exif=exif)
    raw = buffer.getvalue()

    response = client.post(
        "/upload/multipart",
        files={"file": ("rotated.jpg", raw, "image/jpeg")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["file"]["format"] == "jpg"
    assert payload["file"]["width"] == 220
    assert payload["file"]["height"] == 300


def test_invalid_base64_is_rejected() -> None:
    response = client.post(
        "/upload/base64",
        json={"filename": "sample.png", "image_base64": "%%%"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_BASE64"


def test_yunet_multipart_returns_best_face(monkeypatch) -> None:
    detector = FakeDetector()
    monkeypatch.setattr(yunet, "create_detector", lambda *_args, **_kwargs: detector)

    raw = make_image_bytes()
    response = client.post(
        "/face-detection/yunet",
        files={"file": ("sample.png", raw, "image/png")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["faces_count"] == 2
    assert payload["best_face"]["confidence"] == 0.91
    assert detector.input_size == (256, 256)


def test_yunet_base64_returns_no_faces(monkeypatch) -> None:
    detector = EmptyDetector()
    monkeypatch.setattr(yunet, "create_detector", lambda *_args, **_kwargs: detector)

    raw = make_image_bytes()
    encoded = base64.b64encode(raw).decode("ascii")
    response = client.post(
        "/face-detection/yunet/base64",
        json={"filename": "sample.png", "image_base64": encoded},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["faces_count"] == 0
    assert payload["best_face"] is None


def test_sface_multipart_returns_feature_vectors(monkeypatch) -> None:
    monkeypatch.setattr(yunet, "create_detector", lambda *_args, **_kwargs: FakeDetector())
    monkeypatch.setattr(sface, "create_recognizer", lambda *_args, **_kwargs: FakeRecognizer())

    raw = make_image_bytes()
    response = client.post(
        "/face-recognition/sface",
        files={"file": ("sample.png", raw, "image/png")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["faces_count"] == 2
    assert payload["best_face"]["confidence"] == 0.91
    assert payload["best_face"]["feature_size"] == 128


def test_sface_base64_can_return_no_faces(monkeypatch) -> None:
    class EmptyYunetDetector(EmptyDetector):
        def detect(self, _image):
            return None, None

    monkeypatch.setattr(yunet, "create_detector", lambda *_args, **_kwargs: EmptyYunetDetector())
    raw = make_image_bytes()
    encoded = base64.b64encode(raw).decode("ascii")
    response = client.post(
        "/face-recognition/sface/base64",
        json={"filename": "sample.png", "image_base64": encoded},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["faces_count"] == 0
    assert payload["best_face"] is None


class FakeDetector:
    def __init__(self) -> None:
        self.input_size = None

    def setInputSize(self, size):  # noqa: N802 - OpenCV API shape
        self.input_size = size

    def detect(self, _image):
        faces = np.array(
            [
                [10, 20, 30, 40, 15, 25, 35, 25, 20, 30, 15, 35, 25, 35, 0.88],
                [5, 8, 60, 70, 10, 18, 50, 18, 28, 34, 16, 50, 42, 52, 0.91],
            ],
            dtype=np.float32,
        )
        return None, faces


class EmptyDetector:
    def setInputSize(self, size):  # noqa: N802 - OpenCV API shape
        self.input_size = size

    def detect(self, _image):
        return None, None


class FakeRecognizer:
    def alignCrop(self, image, face):  # noqa: N802 - OpenCV API shape
        return image

    def feature(self, _image):  # noqa: N802 - OpenCV API shape
        return None, np.ones((1, 128), dtype=np.float32)
