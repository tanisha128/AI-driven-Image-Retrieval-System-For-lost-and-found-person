# Image Validation Service

Standalone FastAPI service for validating image uploads before any downstream work.

## Run

```bash
cd /workspaces/missingperson/backend/engine
cp .env.example .env
pip install -r requirements.txt
docker compose -f config/docker-compose.yml up -d etcd minio milvus postgres
uvicorn src.app:app --host 0.0.0.0 --port 8000 --reload
```

## Endpoints

- `GET /health`
- `POST /upload/multipart` with `multipart/form-data`
- `POST /upload/base64` with JSON body:
- `POST /face-detection/yunet` with `multipart/form-data`
- `POST /face-detection/yunet/base64` with JSON body:
- `POST /face-recognition/sface` with `multipart/form-data`
- `POST /face-recognition/sface/base64` with JSON body:
- `POST /api/postgres/persons` (PostgreSQL)
- `POST /api/postgres/locations` (PostgreSQL)
- `POST /api/postgres/scars-marks` (PostgreSQL)
- `POST /api/postgres/match-results` (PostgreSQL)

```json
{
  "filename": "sample.png",
  "image_base64": "..."
}
```

## Validation Rules

- Accepted formats: `jpg`, `png`, `webp`
- Maximum size: `10 MB`
- Minimum dimensions: `200 x 200`
- Decode library: OpenCV `cv2.imdecode`
- Color conversion: BGR to RGB
- EXIF orientation: `ImageOps.exif_transpose`

## Face Detection

- Model: `face_detection_yunet_2023mar.onnx`
- OpenCV API: `cv2.FaceDetectorYN`
- Score threshold: `0.85`
- NMS threshold: `0.3`
- Top-k candidates: `5000`
- Best face selection: highest confidence score

## Face Recognition

- Model: `face_recognition_sface_2021dec.onnx`
- OpenCV API: `cv2.FaceRecognizerSF`
- Alignment: YuNet landmarks are used for `alignCrop`
- Feature vector size: `128`

## Model Download

The app downloads YuNet and SFace ONNX files automatically on first use if they are missing, using the OpenCV Zoo URLs defined in `src/models/models.py`.

## Dockerized Milvus

The Docker stack reads credentials from `.env`.

- `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD`: MinIO object store credentials used by Milvus
- `MILVUS_HOST` / `MILVUS_PORT`: optional client connection settings for the FastAPI process
- `MILVUS_USER` / `MILVUS_PASSWORD`: optional Milvus auth credentials if auth is enabled in your deployment