from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import Location, Person
from src.db.session import get_db, init_db as init_postgres_db
from src.routers.postgres import router as postgres_router
from src.routers.lfw_search import router as lfw_router
from src.routers.api import router as api_router
from src.routers.chatbot import router as chatbot_router
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import json
from starlette.middleware.wsgi import WSGIMiddleware

from src.face_detector import build_success_response as build_face_success_response
from src.face_detector import detect_faces_from_raw
from src.face_recognition import build_success_response as build_sface_success_response
from src.face_recognition import recognize_face_from_raw
from src.validator import Base64UploadRequest, build_success_response, decode_base64_payload, validate_and_prepare_image
from src.models.case_models import (
    CaseMetadata,
    StoreCaseResponse,
    SearchSightingResponse,
    SearchResult,
    calculate_composite_score,
    calculate_age_score,
    calculate_gender_score,
    calculate_proximity_score,
)
from src.services.chroma_service import ChromaService
from src.services.sighting_search_service import SightingSearchService, PipelineBConfig
from src.pipeline_c.api import create_pipeline_c_app

logger = logging.getLogger(__name__)
UPLOADS_ROOT = Path(__file__).resolve().parent.parent / "uploads"
DATASET_ROOT = Path(__file__).resolve().parent.parent / "dataset"

# ─── Application ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="Hope in Pixels — AI Missing Person Identification API",
    version="2.1.0",
    description=(
        "End-to-end facial recognition pipeline for missing person identification. "
        "Pipeline A: store missing person embeddings. "
        "Pipeline B: search sighting against stored cases. "
        "Pipeline C: composite scoring + case linking."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS (configurable for production) ──────────────────────────────────────
_CORS_ORIGINS_RAW = os.getenv("CORS_ORIGINS", "*")
_CORS_ORIGINS = (
    [o.strip() for o in _CORS_ORIGINS_RAW.split(",")]
    if _CORS_ORIGINS_RAW != "*"
    else ["*"]
)

milvus_service: ChromaService | None = None
app.add_middleware(
    CORSMiddleware,
    allow_origins=_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Request logging middleware ───────────────────────────────────────────────
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.monotonic()
    response = await call_next(request)
    elapsed_ms = (time.monotonic() - start) * 1000
    logger.info(
        f"{request.method} {request.url.path} "
        f"→ {response.status_code} [{elapsed_ms:.1f}ms]"
    )
    return response

# ─── Routers ─────────────────────────────────────────────────────────────────
app.include_router(api_router)      # Frontend API contract: /api/*
app.include_router(postgres_router) # Raw CRUD: /api/postgres/*
app.include_router(lfw_router)      # LFW dataset: /api/lfw/*
app.include_router(chatbot_router)  # AI Chatbot: /api/chatbot/*

# Pipeline C: Flask sub-app mounted at /api/pipeline-c
app.mount("/api/pipeline-c", WSGIMiddleware(create_pipeline_c_app()))
UPLOADS_ROOT.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_ROOT)), name="uploads")
if DATASET_ROOT.exists():
    app.mount("/dataset", StaticFiles(directory=str(DATASET_ROOT)), name="dataset")


def get_milvus_service(auto_create_collection: bool = True) -> ChromaService:
    """Return a ChromaService instance, creating the collection on demand."""
    global milvus_service

    if milvus_service is None:
        milvus_service = ChromaService()

    if auto_create_collection and not milvus_service.collection_exists():
        milvus_service.create_collection()

    return milvus_service


def normalize_gender_for_db(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip().lower()
    if normalized in ("m", "male"):
        return "male"
    if normalized in ("f", "female"):
        return "female"
    if normalized in ("other", "nonbinary", "non-binary", "nb"):
        return "other"
    if normalized in ("unknown", "u", ""):
        return "unknown"
    return "unknown"


def build_full_name(first_name: str | None, last_name: str | None) -> str | None:
    parts = [part.strip() for part in (first_name, last_name) if part and part.strip()]
    if not parts:
        return None
    return " ".join(parts)


def split_full_name(full_name: str | None) -> tuple[str, str]:
    if not full_name:
        return "", ""
    parts = full_name.split()
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], " ".join(parts[1:])


def format_location_name(location: Location | None) -> str | None:
    if location is None:
        return None
    if location.address:
        return location.address
    parts = [location.city, location.state, location.country]
    return ", ".join([part for part in parts if part]) or None


def persist_upload_image(raw: bytes, filename: str, category: str) -> str:
    """
    Persist an uploaded image to local storage and return its public URL path.
    """
    safe_category = category.strip().lower() if category else "misc"
    category_dir = UPLOADS_ROOT / safe_category
    category_dir.mkdir(parents=True, exist_ok=True)

    extension = Path(filename).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
        extension = ".jpg"

    stored_name = f"{uuid4().hex}{extension}"
    file_path = category_dir / stored_name
    file_path.write_bytes(raw)
    return f"/uploads/{safe_category}/{stored_name}"


async def fetch_person_and_location(
    db: AsyncSession,
    person_id: str,
) -> tuple[Person | None, Location | None]:
    try:
        person_uuid = UUID(person_id)
    except ValueError:
        return None, None

    person = await db.get(Person, person_uuid)
    if person is None:
        return None, None

    result = await db.execute(
        select(Location)
        .where(Location.person_id == person.person_id, Location.location_type == "last_seen")
        .order_by(Location.recorded_at.desc())
    )
    location = result.scalars().first()
    if location is None:
        result = await db.execute(
            select(Location)
            .where(Location.person_id == person.person_id)
            .order_by(Location.recorded_at.desc())
        )
        location = result.scalars().first()

    return person, location


@app.on_event("startup")
def startup_milvus() -> None:
    """Connect to Milvus on first use (not startup)."""
    logger.info("Milvus initialization deferred to first use")


@app.on_event("startup")
async def startup_postgres() -> None:
    """Initialize PostgreSQL tables (and PostGIS extension) on startup."""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            await init_postgres_db()
            logger.info("PostgreSQL startup initialization complete")
            return
        except Exception as exc:
            if attempt < max_retries - 1:
                logger.warning(f"PostgreSQL init attempt {attempt + 1}/{max_retries} failed: {exc}. Retrying...")
                import asyncio
                await asyncio.sleep(2)
            else:
                logger.warning(f"PostgreSQL startup initialization skipped after {max_retries} attempts: {exc}")


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Any, exc: HTTPException) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail:
        payload = detail
    else:
        payload = {"code": "REQUEST_FAILED", "message": str(detail)}
    return JSONResponse(status_code=exc.status_code, content={"error": payload})


@app.get("/health")
def health() -> dict[str, Any]:
    """Health check endpoint with service status."""
    result = {
        "status": "ok",
        "services": {
            "api": "running",
            "milvus": "not_connected",
            "postgres": "not_connected",
        },
        "message": "Services initializing..."
    }
    
    # Check Milvus (non-blocking)
    try:
        if milvus_service is not None:
            # Try to check if connection exists without forcing connection
            result["services"]["milvus"] = "ready_for_connection"
    except Exception as e:
        logger.debug(f"Milvus check failed: {e}")
    
    # Check PostgreSQL (non-blocking)
    try:
        result["services"]["postgres"] = "ready"
    except Exception as e:
        logger.debug(f"PostgreSQL check failed: {e}")
    
    return result


@app.post("/upload/multipart")
async def upload_multipart(file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await file.read()
    filename = file.filename or "image.jpg"
    result = validate_and_prepare_image(raw, filename)
    return build_success_response(result)


@app.post("/upload/base64")
def upload_base64(payload: Base64UploadRequest) -> dict[str, Any]:
    raw = decode_base64_payload(payload.image_base64)
    result = validate_and_prepare_image(raw, payload.filename)
    return build_success_response(result)


@app.post("/face-detection/yunet")
async def face_detection_yunet_multipart(file: UploadFile = File(...), model_path: str | None = None) -> dict[str, Any]:
    raw = await file.read()
    filename = file.filename or "image.jpg"
    result = detect_faces_from_raw(raw, filename, model_path=model_path)
    return build_face_success_response(result)


@app.post("/face-detection/yunet/base64")
def face_detection_yunet_base64(payload: Base64UploadRequest, model_path: str | None = None) -> dict[str, Any]:
    raw = decode_base64_payload(payload.image_base64)
    result = detect_faces_from_raw(raw, payload.filename, model_path=model_path)
    return build_face_success_response(result)


@app.post("/face-recognition/sface")
async def face_recognition_sface_multipart(file: UploadFile = File(...), model_path: str | None = None, yunet_path: str | None = None) -> dict[str, Any]:
    raw = await file.read()
    filename = file.filename or "image.jpg"
    try:
        result = recognize_face_from_raw(raw, filename, model_path=model_path, yunet_path=yunet_path)
        return build_sface_success_response(result)
    except Exception as exc:  # convert unexpected errors to structured HTTPException
        raise HTTPException(status_code=500, detail={"code": "INTERNAL_ERROR", "message": str(exc)})


@app.post("/face-recognition/sface/base64")
def face_recognition_sface_base64(payload: Base64UploadRequest, model_path: str | None = None, yunet_path: str | None = None) -> dict[str, Any]:
    raw = decode_base64_payload(payload.image_base64)
    try:
        result = recognize_face_from_raw(raw, payload.filename, model_path=model_path, yunet_path=yunet_path)
        return build_sface_success_response(result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail={"code": "INTERNAL_ERROR", "message": str(exc)})


# ============================================================================
# Milvus & Case Management Endpoints (Pipeline A & B)
# ============================================================================


@app.get("/milvus/ping")
def milvus_ping() -> dict[str, Any]:
    """Check ChromaDB connectivity."""
    try:
        service = get_milvus_service(auto_create_collection=False)
        service._ensure_connected()
        return {
            "ok": True,
            "message": "ChromaDB is healthy",
            "backend": "chromadb",
        }
    except Exception as exc:
        logger.error(f"ChromaDB ping failed: {exc}")
        raise HTTPException(
            status_code=503,
            detail={"code": "CHROMADB_UNAVAILABLE", "message": str(exc)},
        )


@app.post("/milvus/init")
def milvus_init(force: bool = False) -> dict[str, Any]:
    """
    Initialize ChromaDB vector store and create collection.

    🎯 PHOTO REQUIREMENT: None - this just sets up the vector store

    Args:
        force: If True, drop and recreate collection (WARNING: deletes all data!)

    Returns:
        Initialization status
    """
    try:
        global milvus_service
        service = get_milvus_service(auto_create_collection=False)
        milvus_service = service
        created = milvus_service.create_collection(force=force)
        return {
            "ok": True,
            "message": "ChromaDB collection initialised" if created else "Collection already exists",
            "collection_name": ChromaService.COLLECTION_NAME,
            "backend": "chromadb",
        }
    except Exception as exc:
        logger.error(f"ChromaDB initialisation failed: {exc}")
        raise HTTPException(status_code=500, detail={"code": "CHROMADB_INIT_FAILED", "message": str(exc)})


@app.post("/cases/store")
async def store_missing_person_case(
    file: UploadFile = File(...),
    person_id: str | None = Form(default=None),
    first_name: str | None = Form(default=None),
    last_name: str | None = Form(default=None),
    age: int | None = Form(default=None),
    date_of_incident: str | None = Form(default=None),  # ISO-8601: when they went missing
    gender: str | None = Form(default=None),
    location_lat: float | None = Form(default=None),
    location_lon: float | None = Form(default=None),
    location_name: str | None = Form(default=None),
    description: str | None = Form(default=None),
    db: AsyncSession = Depends(get_db),
) -> StoreCaseResponse:
    """
    Store a missing person case with face embedding.
    
    📸 PHOTO REQUIREMENT: YES - This is PIPELINE A (STORE)
    
    **When this endpoint needs photos:**
    - Upload a clear photo of the missing person's face
    - Photo will be:
      1. Validated (format, size, dimensions)
      2. Face detected with YuNet model
      3. Face recognized with SFace model → 128-dim embedding
    4. Metadata stored in PostgreSQL
    5. Embedding stored in Milvus (linked by person_id)
    
    **Photo Requirements:**
    - Format: JPG, PNG, or WebP
    - Size: < 10 MB
    - Min dimensions: 200x200 pixels
    - Must contain a clear, frontal face
    
    Args:
        file: Image file (multipart form)
        person_id: PostgreSQL person_id (optional)
        first_name: First name (optional if person_id provided)
        last_name: Last name (optional if person_id provided)
        age: Age (0-120, optional if person_id provided)
        gender: Gender (M/F/Other, optional if person_id provided)
        location_lat: Latitude where last seen (optional)
        location_lon: Longitude where last seen (optional)
        location_name: Location name (optional)
        description: Physical description (optional)
    
    Returns:
        StoreCaseResponse with Milvus ID
    """
    try:
        service = get_milvus_service()

        # Step 1: Validate image
        raw = await file.read()
        filename = file.filename or "missing_person.jpg"
        validate_and_prepare_image(raw, filename)
        stored_image_path = persist_upload_image(raw, filename, "missing")

        # Step 2: Detect face
        detection_result = detect_faces_from_raw(raw, filename)
        if not detection_result.best_face:
            raise HTTPException(status_code=400, detail={"code": "NO_FACE_DETECTED", "message": "No face found in image"})

        # Step 3: Recognize face → get embedding
        recognition_result = recognize_face_from_raw(raw, filename)
        if not recognition_result.best_face:
            raise HTTPException(status_code=400, detail={"code": "FACE_RECOGNITION_FAILED", "message": "Could not generate face embedding"})

        embedding = recognition_result.best_face.feature

        # Step 4: Ensure PostgreSQL record exists
        # Parse date_of_incident safely
        from datetime import date as _date

        incident_parsed: _date | None = None
        if date_of_incident:
            try:
                incident_parsed = _date.fromisoformat(date_of_incident)
            except ValueError:
                raise HTTPException(
                    status_code=400,
                    detail={"code": "INVALID_DATE_OF_INCIDENT", "message": "date_of_incident must be YYYY-MM-DD"},
                )

        async with db.begin():
            if person_id:
                try:
                    person_uuid = UUID(person_id)
                except ValueError:
                    raise HTTPException(
                        status_code=400,
                        detail={"code": "INVALID_PERSON_ID", "message": "person_id must be a UUID"},
                    )
                person = await db.get(Person, person_uuid)
                if person is None:
                    raise HTTPException(
                        status_code=404,
                        detail={"code": "PERSON_NOT_FOUND", "message": "person_id not found"},
                    )
                gender_for_milvus = person.gender
                age_for_milvus = person.reported_age
                # Use DB-stored incident date if available
                incident_parsed = person.date_of_incident or incident_parsed
                if not person.image_path:
                    person.image_path = stored_image_path
            else:
                full_name = build_full_name(first_name, last_name)
                gender_for_milvus = normalize_gender_for_db(gender)
                age_for_milvus = age
                person = Person(
                    record_type="missing",
                    full_name=full_name,
                    gender=gender_for_milvus,
                    reported_age=age,
                    date_of_incident=incident_parsed,
                    image_path=stored_image_path,
                )
                db.add(person)
                await db.flush()

            if location_lat is not None or location_lon is not None or location_name:
                location = Location(
                    person_id=person.person_id,
                    location_type="last_seen",
                    latitude=location_lat,
                    longitude=location_lon,
                    address=location_name,
                )
                db.add(location)

        await db.refresh(person)

        # Step 5: Store in ChromaDB
        service.insert_case(
            person_id=str(person.person_id),
            embedding=embedding,
            source_type="CASE",
            is_active=True,
            gender=gender_for_milvus,
            age=age_for_milvus,
            latitude=location_lat,
            longitude=location_lon,
            date_of_incident_iso=incident_parsed.isoformat() if incident_parsed else None,
        )

        return StoreCaseResponse(
            ok=True,
            message=f"Person {person.person_id} stored successfully",
            person_id=str(person.person_id),
            embedding_id=0,
            milvus_id=0,
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error storing case: {exc}")
        raise HTTPException(status_code=500, detail={"code": "STORAGE_FAILED", "message": str(exc)})


@app.post("/cases/search")
async def search_sighting_against_cases(
    file: UploadFile = File(...),
    sighting_age: int | None = Form(default=None),
    sighting_gender: str | None = Form(default=None),
    sighting_location_lat: float | None = Form(default=None),
    sighting_location_lon: float | None = Form(default=None),
    sighting_location_name: str | None = Form(default=None),
    sighting_date: str | None = Form(default=None),  # ISO-8601 when person was spotted
    limit: int = Form(default=20),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Search PIPELINE B (SEARCH) - Query a sighting photo against stored missing person cases.
    
    📸 PHOTO REQUIREMENT: YES - This is PIPELINE B (SEARCH)
    
    **When this endpoint needs photos:**
    - Upload a photo from a sighting/camera
    - Photo will be:
      1. Validated (format, size, dimensions)
      2. Face detected with YuNet
      3. Face recognized with SFace → 128-dim embedding
      4. Searched against stored cases using Milvus ANN (IP metric)
      5. Scored against all stored cases using composite scoring
    
    **Photo Requirements:**
    - Same as /cases/store
    - Will perform ANN (Approximate Nearest Neighbor) search
    - Returns matches with composite scores
    
    **Threshold Decisions:**
    - Score ≥ 0.85 → STRONG_MATCH (auto-alert)
    - 0.65 - 0.84 → POSSIBLE_MATCH (manual review)
    - < 0.65 → NO_MATCH (logged only)
    
    **Pipeline B Stages:**
    1. Build filter expression (source_type="CASE", is_active=true)
    2. ANN search in Milvus (IP metric, K=20, ef=64)
    3. Apply score filtering (face_similarity >= 0.50)
    4. Apply composite scoring (70% face, 10% age, 10% gender, 10% proximity)
    5. Group by person_id (keep max score)
    6. Classify by threshold
    7. Return top 3 matches with breakdown
    
    Args:
        file: Sighting image file
        sighting_age: Apparent age (optional, for scoring)
        sighting_gender: Apparent gender (optional, for scoring)
        sighting_location_lat: Sighting latitude (optional, for proximity scoring)
        sighting_location_lon: Sighting longitude (optional, for proximity scoring)
        sighting_location_name: Sighting location name (optional)
        limit: Max Milvus results to process (before grouping/filtering)
    
    Returns:
        {
            "ok": bool,
            "top_matches": [
                {
                    "person_id": "...",
                    "score": 0.91,
                    "label": "STRONG_MATCH",
                    "face_similarity": 0.88,
                    "age_score": 1.0,
                    "gender_score": 1.0,
                    "proximity_score": 0.5
                }
            ],
            "total_candidates": N,
            "threshold_decision": "strong_match|possible_match|no_match"
        }
    """
    try:
        milvus_service = get_milvus_service()

        # Step 1: Validate image
        raw = await file.read()
        filename = file.filename or "sighting.jpg"
        validate_and_prepare_image(raw, filename)

        # Step 2: Detect face
        detection_result = detect_faces_from_raw(raw, filename)
        if not detection_result.best_face:
            return {
                "ok": True,
                "top_matches": [],
                "total_candidates": 0,
                "threshold_decision": "no_match",
            }

        # Step 3: Recognize face → get embedding (128-dim, L2-normalized)
        recognition_result = recognize_face_from_raw(raw, filename)
        if not recognition_result.best_face:
            return {
                "ok": True,
                "top_matches": [],
                "total_candidates": 0,
                "threshold_decision": "no_match",
            }

        sighting_embedding = recognition_result.best_face.feature

        # Initialize Pipeline B search service
        collection = milvus_service.get_collection()
        search_config = PipelineBConfig(limit=limit)
        search_service = SightingSearchService(collection, search_config)

        # Prepare sighting metadata for Pipeline B
        sighting_metadata = {
            "age": sighting_age,
            "gender": sighting_gender,
            "latitude": sighting_location_lat,
            "longitude": sighting_location_lon,
            "sighting_date": sighting_date,   # passed to compute_age_score for historical accuracy
        }

        # Execute Pipeline B: search + score + rank
        pipeline_result = search_service.pipeline_b_search(
            embedding=sighting_embedding,
            sighting_metadata=sighting_metadata,
            top_n=3,  # Return top 3 matches
        )

        return {
            "ok": True,
            **pipeline_result,
        }

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error searching cases (Pipeline B): {exc}")
        raise HTTPException(
            status_code=500,
            detail={"code": "SEARCH_FAILED", "message": str(exc)}
        )


@app.get("/cases/info")
def get_database_info() -> dict[str, Any]:
    """
    Get information about stored cases in Milvus.
    
    Returns:
        Number of stored cases and database stats
    """
    if milvus_service is None:
        return {"ok": False, "message": "Milvus not initialized"}

    try:
        all_cases = milvus_service.get_all_cases(limit=1000)
        return {
            "ok": True,
            "total_cases": len(all_cases),
            "cases": all_cases,
        }
    except Exception as exc:
        logger.error(f"Error getting database info: {exc}")
        raise HTTPException(status_code=500, detail={"code": "INFO_FAILED", "message": str(exc)})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=5000, reload=False)
