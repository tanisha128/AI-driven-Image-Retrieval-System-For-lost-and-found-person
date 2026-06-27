from __future__ import annotations

from pathlib import Path
from urllib.request import urlopen

MODELS = {
    "face_detection_yunet_2023mar.onnx": (
        "https://github.com/opencv/opencv_zoo/raw/main/models/"
        "face_detection_yunet/face_detection_yunet_2023mar.onnx"
        "?download=true"
    ),
    "face_recognition_sface_2021dec.onnx": (
        "https://github.com/opencv/opencv_zoo/raw/main/models/"
        "face_recognition_sface/face_recognition_sface_2021dec.onnx"
        "?download=true"
    ),
}


def model_url(model_name: str) -> str:
    try:
        return MODELS[model_name]
    except KeyError as exc:
        raise KeyError(f"Unknown model: {model_name}") from exc


def ensure_model_file(model_name: str, model_dir: Path) -> Path:
    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / model_name
    if model_path.is_file():
        return model_path

    download_model(model_name, model_path)
    return model_path


def download_model(model_name: str, destination: Path) -> None:
    url = model_url(model_name)
    with urlopen(url) as response:
        destination.write_bytes(response.read())
