"""
LFW Face Similarity Search Router
===================================
Endpoints:
  POST /api/lfw/search          Upload image → find top-N similar persons
  GET  /api/lfw/persons/{id}    Get person metadata from PostgreSQL
  GET  /api/lfw/stats           Collection statistics
  GET  /api/lfw/persons         List all persons (paginated)
"""
from __future__ import annotations

import io
import logging
import os
import tempfile
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api/lfw", tags=["LFW Face Search"])

# ─── ChromaDB client ─────────────────────────────────────────────────────────
_CHROMA_PATH       = os.getenv("CHROMA_PERSIST_DIR", "./volumes/chroma")
_LFW_COLLECTION    = "missing_person_embeddings"
_chroma_client     = None
_lfw_collection    = None


def _get_lfw_collection():
    global _chroma_client, _lfw_collection
    if _lfw_collection is not None:
        return _lfw_collection
    import chromadb
    from chromadb.config import Settings
    os.makedirs(_CHROMA_PATH, exist_ok=True)
    _chroma_client = chromadb.PersistentClient(
        path=_CHROMA_PATH,
        settings=Settings(anonymized_telemetry=False),
    )
    try:
        _lfw_collection = _chroma_client.get_collection(_LFW_COLLECTION)
        log.info(f"LFW collection loaded: {_lfw_collection.count()} vectors")
    except Exception:
        _lfw_collection = None
        log.warning(f"LFW ChromaDB collection '{_LFW_COLLECTION}' not found — run ingestion pipeline first")
    return _lfw_collection


def _get_embedding(img_bytes: bytes) -> list[float]:
    """Generate ArcFace embedding from raw image bytes."""
    try:
        from deepface import DeepFace
    except ImportError:
        raise HTTPException(500, "deepface not installed")

    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as f:
        f.write(img_bytes)
        tmp_path = f.name

    try:
        # 1. Get face embedding
        result = DeepFace.represent(
            img_path=tmp_path,
            model_name="ArcFace",
            enforce_detection=False,
            detector_backend="skip",
        )
        embedding = result[0]["embedding"]
        
    except Exception as e:
        raise HTTPException(422, f"Face extraction failed: {e}")
    finally:
        os.unlink(tmp_path)

    return embedding


def _get_postgres_conn():
    """Return a psycopg2 connection or None."""
    try:
        import psycopg2
        db_url = os.getenv("DATABASE_URL", "")
        conn_str = db_url.replace("postgresql+asyncpg://", "postgresql://")
        return psycopg2.connect(conn_str)
    except Exception:
        return None


# ─── Endpoints ───────────────────────────────────────────────────────────────

@router.post("/search", summary="Search similar faces in LFW dataset")
async def search_face(
    file: UploadFile = File(..., description="Upload a face photo (JPG/PNG)"),
    top_k: int = Query(10, ge=1, le=50, description="Number of results"),
    threshold: float = Query(0.4, ge=0.0, le=1.0, description="Min similarity score"),
):
    """
    Upload a face photo → find the most similar persons in the LFW dataset.

    **Flow:**
    1. Extract ArcFace embedding from uploaded image
    2. Analyze image to predict Age and Gender
    3. Query ChromaDB cosine similarity
    4. Enrich top matches with PostgreSQL metadata
    5. Return ranked results

    **Score interpretation:**
    - 0.85+ → Very likely same person
    - 0.70–0.84 → Strong match
    - 0.50–0.69 → Moderate match
    - < 0.50 → Weak / unlikely
    """
    collection = _get_lfw_collection()
    if collection is None:
        raise HTTPException(
            503,
            detail={
                "error": "LFW embeddings not loaded",
                "hint": "Run: python scripts/ingest_lfw_dataset.py",
            },
        )

    # Read image
    img_bytes = await file.read()
    if not img_bytes:
        raise HTTPException(400, "Empty file uploaded")

    # Generate embedding
    embedding = _get_embedding(img_bytes)

    # Query ChromaDB
    n = min(top_k * 2, collection.count())  # over-fetch to filter by threshold
    if n == 0:
        raise HTTPException(503, "No embeddings in collection")

    results = collection.query(
        query_embeddings=[embedding],
        n_results=n,
        include=["metadatas", "distances"],
    )

    # Build result list
    matches = []
    seen_persons: set[str] = set()

    for doc_id, meta, dist in zip(
        results["ids"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        similarity = round(1.0 - float(dist), 4)
        if similarity < threshold:
            continue

        person_id = meta.get("person_id", "")
        # De-duplicate: show best match per person
        if person_id in seen_persons:
            continue
        seen_persons.add(person_id)

        match = {
            "rank":           len(matches) + 1,
            "person_id":      person_id,
            "full_name":      meta.get("full_name", "Unknown"),
            "image_path":     meta.get("image_path", ""),
            "similarity":     similarity,
            "confidence":     _score_label(similarity),
            "is_primary":     meta.get("is_primary", False),
            "source":         meta.get("source", "LFW"),
            "doc_id":         doc_id,
        }
        matches.append(match)

        if len(matches) >= top_k:
            break

    # Enrich with PostgreSQL metadata
    if matches:
        pg = _get_postgres_conn()
        if pg:
            _enrich_with_postgres(pg, matches)
            pg.close()

    return {
        "query_file":       file.filename,
        "total_results":    len(matches),
        "threshold":        threshold,
        "collection_size":  collection.count(),
        "matches":          matches,
    }


def _score_label(sim: float) -> str:
    if sim >= 0.85:
        return "Very High"
    if sim >= 0.70:
        return "High"
    if sim >= 0.55:
        return "Moderate"
    if sim >= 0.40:
        return "Low"
    return "Very Low"


def _enrich_with_postgres(conn, matches: list[dict]):
    """Add PostgreSQL metadata (age, gender, location) to each match."""
    try:
        cur = conn.cursor()
        for m in matches:
            pid = m.get("person_id")
            if not pid:
                continue
            try:
                cur.execute("""
                    SELECT p.gender, p.reported_age, p.predicted_age,
                           p.record_type, p.status, p.skin_tone,
                           p.height_cm, p.weight_kg, p.date_of_incident,
                           l.area_name, l.city, l.latitude, l.longitude
                    FROM lfw_persons p
                    LEFT JOIN lfw_locations l ON l.person_id = p.csv_person_id
                    WHERE p.csv_person_id = %s
                    LIMIT 1
                """, (int(pid),))
                row = cur.fetchone()
                if row:
                    m["gender"]         = row[0]
                    m["reported_age"]   = row[1]
                    m["predicted_age"]  = row[2]
                    m["record_type"]    = row[3]
                    m["status"]         = row[4]
                    m["skin_tone"]      = row[5]
                    m["height_cm"]      = row[6]
                    m["weight_kg"]      = row[7]
                    m["date_of_incident"] = str(row[8]) if row[8] else None
                    m["last_seen_area"]  = row[9]
                    m["city"]            = row[10]
                    m["latitude"]        = row[11]
                    m["longitude"]       = row[12]
            except Exception as e:
                log.debug(f"PG enrich failed for person {pid}: {e}")
        cur.close()
    except Exception as e:
        log.warning(f"PostgreSQL enrichment error: {e}")


@router.get("/stats", summary="LFW collection statistics")
async def get_stats():
    """Get statistics about the LFW ChromaDB collection."""
    collection = _get_lfw_collection()

    if collection is None:
        return {
            "status": "not_loaded",
            "collection": _LFW_COLLECTION,
            "total_vectors": 0,
            "hint": "Run: python scripts/ingest_lfw_dataset.py",
        }

    count = collection.count()

    # Try to get person count from PostgreSQL
    pg_persons = None
    pg_locations = None
    pg = _get_postgres_conn()
    if pg:
        try:
            cur = pg.cursor()
            cur.execute("SELECT COUNT(*) FROM lfw_persons")
            pg_persons = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM lfw_locations")
            pg_locations = cur.fetchone()[0]
            cur.close()
        except Exception:
            pass
        pg.close()

    return {
        "status":           "ready",
        "collection":       _LFW_COLLECTION,
        "total_vectors":    count,
        "chroma_path":      _CHROMA_PATH,
        "pg_persons":       pg_persons,
        "pg_locations":     pg_locations,
        "embedding_model":  "ArcFace (512-dim)",
        "distance_metric":  "cosine",
    }


@router.get("/persons", summary="List all persons in LFW dataset")
async def list_persons(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    record_type: Optional[str] = Query(None, description="Filter: 'missing' or 'found'"),
    gender: Optional[str] = Query(None),
):
    """List persons from PostgreSQL with pagination."""
    pg = _get_postgres_conn()
    if pg is None:
        raise HTTPException(503, "PostgreSQL not available")

    try:
        cur = pg.cursor()
        offset = (page - 1) * page_size

        where_clauses = []
        params: list[Any] = []
        if record_type:
            where_clauses.append("record_type = %s")
            params.append(record_type)
        if gender:
            where_clauses.append("LOWER(gender) = LOWER(%s)")
            params.append(gender)

        where = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""

        cur.execute(f"SELECT COUNT(*) FROM lfw_persons {where}", params)
        total = cur.fetchone()[0]

        cur.execute(f"""
            SELECT csv_person_id, full_name, gender, reported_age, predicted_age,
                   record_type, status, skin_tone, height_cm, weight_kg,
                   date_of_incident
            FROM lfw_persons {where}
            ORDER BY csv_person_id
            LIMIT %s OFFSET %s
        """, params + [page_size, offset])

        rows = cur.fetchall()
        cur.close()
        pg.close()

        persons = [
            {
                "person_id":       r[0],
                "full_name":       r[1],
                "gender":          r[2],
                "reported_age":    r[3],
                "predicted_age":   r[4],
                "record_type":     r[5],
                "status":          r[6],
                "skin_tone":       r[7],
                "height_cm":       r[8],
                "weight_kg":       r[9],
                "date_of_incident": str(r[10]) if r[10] else None,
            }
            for r in rows
        ]

        return {
            "page":      page,
            "page_size": page_size,
            "total":     total,
            "persons":   persons,
        }

    except Exception as e:
        pg.close()
        raise HTTPException(500, f"Database error: {e}")


@router.get("/persons/{person_id}", summary="Get person details + location")
async def get_person(person_id: int):
    """Get full metadata for a person from PostgreSQL."""
    pg = _get_postgres_conn()
    if pg is None:
        raise HTTPException(503, "PostgreSQL not available")

    try:
        cur = pg.cursor()
        cur.execute("""
            SELECT csv_person_id, full_name, gender, reported_age, predicted_age,
                   age_confidence, record_type, status, skin_tone,
                   height_cm, weight_kg, reporter_name,
                   date_of_incident, date_of_upload
            FROM lfw_persons WHERE csv_person_id = %s
        """, (person_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, f"Person {person_id} not found")

        person = {
            "person_id":       row[0],
            "full_name":       row[1],
            "gender":          row[2],
            "reported_age":    row[3],
            "predicted_age":   row[4],
            "age_confidence":  row[5],
            "record_type":     row[6],
            "status":          row[7],
            "skin_tone":       row[8],
            "height_cm":       row[9],
            "weight_kg":       row[10],
            "reporter_name":   row[11],
            "date_of_incident": str(row[12]) if row[12] else None,
            "date_of_upload":  str(row[13]) if row[13] else None,
        }

        # Fetch location
        cur.execute("""
            SELECT area_name, location_type, latitude, longitude,
                   city, state, country, recorded_at
            FROM lfw_locations WHERE person_id = %s
        """, (person_id,))
        loc_row = cur.fetchone()
        if loc_row:
            person["location"] = {
                "area_name":     loc_row[0],
                "location_type": loc_row[1],
                "latitude":      loc_row[2],
                "longitude":     loc_row[3],
                "city":          loc_row[4],
                "state":         loc_row[5],
                "country":       loc_row[6],
                "recorded_at":   str(loc_row[7]) if loc_row[7] else None,
            }

        cur.close()
        pg.close()
        return person

    except HTTPException:
        raise
    except Exception as e:
        pg.close()
        raise HTTPException(500, f"Database error: {e}")
