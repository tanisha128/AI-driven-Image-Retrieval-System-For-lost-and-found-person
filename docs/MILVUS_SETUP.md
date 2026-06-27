# Milvus Setup & Case Management System

## 🎯 What Was Just Set Up

This project now has a complete **Missing Person Face Search Pipeline** with two main workflows:

### **PIPELINE A — STORE (Missing Person Cases)**
Store missing person's face embedding and metadata in Milvus database.

**Flow:**
1. Upload photo of missing person
2. Extract face embedding (SFace 128-dim vector)
3. Store with metadata (name, age, gender, location, description)
4. Indexed in Milvus for fast searching

**Endpoint:** `POST /cases/store`

---

### **PIPELINE B — SEARCH (Sighting Matching)**
Search a sighting photo against all stored missing person cases.

**Flow:**
1. Upload sighting/surveillance photo
2. Extract face embedding
3. Find similar embeddings using Milvus ANN search
4. Score matches using composite scoring:
   - 0.70 × face similarity
   - 0.10 × age match
   - 0.10 × gender match
   - 0.10 × proximity (location)
5. Return ranked results with threshold decision

**Endpoint:** `POST /cases/search`

---

## 📸 Photo Requirements Summary

### **When Photos Are Needed**

| Feature | Use Case | Photo Type | Count |
|---------|----------|-----------|-------|
| [/cases/store](#pipeline-a--store) | Register missing person | Clear face photo | 1+ per case |
| [/cases/search](#pipeline-b--search) | Query sighting | Surveillance photo | Unlimited |
| [/milvus/init](#initialization) | DB setup | None | N/A |
| [/cases/info](#database-info) | Query database | None | N/A |

### **Photo Specifications**

✅ **Requirements:**
- Format: JPG, PNG, or WebP
- Size: < 10 MB
- Minimum dimensions: 200 × 200 pixels
- Must contain a visible face
- Frontal or near-frontal preferred

❌ **Unsuitable:**
- Blurry or heavily pixelated
- No visible face
- Extreme angles/profile
- Heavy occlusion (hat, scarf, etc.)

---

## 🚀 Quick Start Guide

### **Step 0: Start Milvus**

Milvus is the vector database. Two options:

**Option A: Docker (Recommended)**
```bash
docker run -d --rm --name milvus \
  -p 19530:19530 \
  -p 9091:9091 \
  milvusdb/milvus:latest
```

**Option B: Local Installation**
```bash
# If Milvus is already installed locally
milvus server start
```

Verify Milvus is running:
```bash
curl localhost:19530
```

### **Step 1: Install Backend Dependencies**
```bash
cd /workspaces/missingperson/backend/engine
cp .env.example .env
pip install -r requirements.txt
```

### **Step 2: Start FastAPI Server**
```bash
docker compose -f config/docker-compose.yml up -d etcd minio milvus postgres
uvicorn src.app:app --host 0.0.0.0 --port 8000 --reload
```

Server will be available at: `http://localhost:8000`

API docs: `http://localhost:8000/docs`

### **Step 3: Initialize Milvus Collection**
```bash
curl -X POST http://localhost:8000/milvus/init
```

Response:
```json
{
  "ok": true,
  "message": "Milvus collection initialized",
  "collection_name": "missing_person_cases",
  "schema": {
    "fields": [
      "id (auto-pk)",
      "case_id",
      "embedding (128-dim)",
      "first_name",
      "last_name",
      ...
    ]
  }
}
```

---

## 📖 API Endpoints

### **1. Health Check**
```bash
GET /health
```
Response: `{"status": "ok"}`

### **Environment Variables**

Create a `.env` file from `.env.example` before starting the stack.

- `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD`: credentials for the MinIO service used by Milvus
- `MILVUS_HOST` / `MILVUS_PORT`: client connection settings for FastAPI
- `MILVUS_USER` / `MILVUS_PASSWORD`: optional Milvus auth credentials

---

### **2. Milvus Initialization**
```bash
POST /milvus/init?force=false
```

**When to use:**
- First time setup
- Reset database (set force=true)

**Photo needed:** No

---

### **3. Store Missing Person Case** (PIPELINE A)
```bash
POST /cases/store
```

**📸 PHOTO NEEDED: YES**

**Request (multipart/form-data):**
```
File: file (missing_person_photo.jpg)
Form fields:
  - case_id: "CASE-2026-001"
  - first_name: "John"
  - last_name: "Doe"
  - age: 25 (0-120)
  - gender: "M" (M/F/Other)
  - location_lat: 40.7128 (optional)
  - location_lon: -74.0060 (optional)
  - location_name: "Times Square" (optional)
  - description: "Last seen wearing..." (optional)
```

**Response:**
```json
{
  "ok": true,
  "message": "Case CASE-2026-001 stored successfully",
  "case_id": "CASE-2026-001",
  "milvus_id": 447123456789
}
```

**Errors:**
- `NO_FACE_DETECTED`: No face in photo
- `INVALID_FILE_TYPE`: Unsupported format
- `FILE_TOO_LARGE`: > 10 MB
- `IMAGE_TOO_SMALL`: < 200×200 pixels

**Example cURL:**
```bash
curl -X POST http://localhost:8000/cases/store \
  -F "file=@missing_person.jpg" \
  -F "case_id=CASE-2026-001" \
  -F "first_name=John" \
  -F "last_name=Doe" \
  -F "age=25" \
  -F "gender=M" \
  -F "location_name=Times Square"
```

---

### **4. Search Sighting Against Cases** (PIPELINE B)
```bash
POST /cases/search
```

**📸 PHOTO NEEDED: YES**

**Request (multipart/form-data):**
```
File: file (sighting_photo.jpg)
Form fields:
  - sighting_age: 25 (optional, helps scoring)
  - sighting_gender: "M" (optional)
  - sighting_location_lat: 40.7128 (optional)
  - sighting_location_lon: -74.0060 (optional)
  - sighting_location_name: "Times Square" (optional)
  - limit: 20 (max results)
```

**Response:**
```json
{
  "ok": true,
  "matches_found": 3,
  "threshold_decision": "strong_match",
  "results": [
    {
      "rank": 1,
      "case_id": "CASE-2026-001",
      "first_name": "John",
      "last_name": "Doe",
      "similarity_score": 0.9234,
      "composite_score": 0.8923,
      "age_score": 1.0,
      "gender_match": true,
      "proximity_score": 0.95,
      "metadata": {
        "age": 25,
        "gender": "M",
        "location": "Times Square",
        "description": "...",
        "is_active": true
      }
    }
  ]
}
```

**Threshold Decisions:**
- `strong_match` (≥ 0.85): Auto-alert, high confidence
- `possible_match` (0.65-0.84): Queue for manual review
- `no_match` (< 0.65): Log only, no alert

**Example cURL:**
```bash
curl -X POST http://localhost:8000/cases/search \
  -F "file=@sighting.jpg" \
  -F "sighting_age=25" \
  -F "sighting_gender=M" \
  -F "limit=20"
```

---

### **5. Get Database Info**
```bash
GET /cases/info
```

**Response:**
```json
{
  "ok": true,
  "total_cases": 42,
  "cases": [
    {
      "case_id": "CASE-2026-001",
      "first_name": "John",
      "last_name": "Doe",
      "age": 25,
      "gender": "M",
      ...
    }
  ]
}
```

**Photo needed:** No

---

## 🧪 Testing with Synthetic Photos

### **Generate Test Photos (No Real Photos Yet)**

```python
from test_photo_requirements import (
    make_test_person_photos,  # For PIPELINE A
    make_test_sighting_photos,  # For PIPELINE B
    get_test_case_metadata
)

# Generate 5 synthetic photos of "missing persons"
person_photos = make_test_person_photos(count=5)

# Generate 5 synthetic "sighting" photos
sighting_photos = make_test_sighting_photos(count=5)
```

### **Run Integration Tests**

```bash
# All tests
pytest tests/test_milvus_integration.py -v -s

# Specific test class (case storage)
pytest tests/test_milvus_integration.py::TestCaseStorage -v -s

# Specific test (exact matching)
pytest tests/test_milvus_integration.py::TestCaseSearch::test_search_exact_match -v -s
```

### **Manual Testing Steps**

```bash
# 1. Initialize DB
curl -X POST http://localhost:8000/milvus/init

# 2. Store test case (you'll need a real or generated photo)
# Use: scripts/test_photo_requirements.py to generate

# 3. Search
curl -X POST http://localhost:8000/cases/search \
  -F "file=@test_photo.jpg"
```

---

## 📊 Data Models Created

### **Case Models** (`src/models/case_models.py`)
- `CaseMetadata`: Missing person information
- `StoreCaseRequest/Response`: API request/response
- `SearchResult`: Individual match result
- `SearchSightingResponse`: Search response
- `ScoringWeights`: Configurable composite score weights
- `ThresholdDecision`: Score thresholds

### **Milvus Service** (`src/services/milvus_service.py`)
- `MilvusService`: Complete database operations
  - `create_collection()`: Initialize schema
  - `insert_case()`: Store embedding + metadata
  - `search_similar()`: ANN search with metadata
  - `get_case_by_id()`, `update_case_status()`, `delete_case()`

---

## 🎯 Photo Workflow Timeline

### **Phase 1: Development & Testing (Current)**
- ✅ Use synthetic test photos
- ✅ File: `scripts/test_photo_requirements.py`
- ✅ Run: `pytest tests/test_milvus_integration.py -v -s`
- ✅ Validate scoring algorithms
- ✅ Test threshold logic

### **Phase 2: Real Photos Integration (Next)**
📸 **You'll provide:**
- Photos of 10-20 missing persons (clear face photos)
- Surveillance/sighting photos for testing matching
- Real location data and metadata

📸 **What happens:**
- Upload to `/cases/store` for each missing person
- Test `/cases/search` with sighting photos
- Verify real-world performance

### **Phase 3: Production Deployment**
- Continuous updates of missing person database
- Real surveillance footage processing
- Live matching alerts for strong matches

---

## 📋 Configuration & Customization

### **Scoring Weights** (`src/models/case_models.py`)
```python
ScoringWeights(
    face_similarity=0.70,  # Face embedding similarity
    age_score=0.10,        # Age match
    gender_weight=0.10,    # Gender match
    proximity_weight=0.10  # Location proximity
)
```

Adjust weights based on priorities.

### **Threshold Levels** (`src/models/case_models.py`)
```python
ThresholdDecision(
    strong_match=0.85,           # Auto-alert
    possible_match_min=0.65,
    possible_match_max=0.84,     # Manual review
    no_match=0.65                # Below = no match
)
```

Tune based on false positive/negative tolerance.

### **Search Parameters** (`src/services/milvus_service.py`)
```python
search_params = {
    "metric_type": "L2",      # Euclidean distance
    "params": {"nprobe": 10}  # Clusters to probe
}
```

Increase `nprobe` for better accuracy (slower).

---

## 🔧 Troubleshooting

### **"MILVUS_NOT_INITIALIZED"**
```bash
# Solution: Call initialization endpoint
curl -X POST http://localhost:8000/milvus/init
```

### **"NO_FACE_DETECTED"**
- Photo quality too low
- Face not visible/clear
- Try different angle
- Verify file format

### **Connection refused (Milvus)**
```bash
# Check if Milvus is running
curl localhost:19530

# If not running, start it:
docker run -d --rm --name milvus -p 19530:19530 -p 9091:9091 milvusdb/milvus:latest

# Or local:
milvus server start
```

### **"FILE_TOO_LARGE"**
- Compress image
- Max size: 10 MB
- Reduce dimensions if very high-res

---

## 📚 Key Concepts

### **Face Embedding**
- 128-dimensional vector representing face
- Generated by SFace model
- Used for similarity comparison
- Stored in Milvus with metadata

### **ANN (Approximate Nearest Neighbor) Search**
- Fast vector similarity search
- Finds closest embeddings to query
- HNSW (Hierarchical Navigable Small World) index
- Much faster than exact search

### **Composite Score**
- Weighted combination of multiple factors:
  1. Face embedding similarity (70%)
  2. Age match (10%)
  3. Gender match (10%)
  4. Location proximity (10%)
- Ranges 0.0 to 1.0

### **Threshold Decision**
- Strong match (≥ 0.85): High confidence match
- Possible match (0.65-0.84): Worth investigating
- No match (< 0.65): Different person

---

## 📞 Next Steps

### **Immediate (Testing Phase)**
1. Start Milvus: `docker run -d ... milvusdb/milvus:latest`
2. Install requirements: `pip install -r requirements.txt`
3. Start server: `uvicorn src.app:app --reload`
4. Run tests: `pytest tests/test_milvus_integration.py -v -s`
5. Verify all endpoints work with synthetic photos

### **When You Have Real Photos**
1. Collect missing person photos (10+)
2. Collect sighting test photos (50+)
3. Upload missing persons to `/cases/store`
4. Test sighting matching with `/cases/search`
5. Validate scoring accuracy and thresholds

### **Production Preparation**
1. Optimize Milvus performance
2. Add user authentication
3. Set up alerting system
4. Create web UI for officers
5. Add case management features
6. Create audit logs

---

## 📝 Files Reference

| File | Purpose |
|------|---------|
| `src/app.py` | FastAPI endpoints (updated with new endpoints) |
| `src/models/case_models.py` | Pydantic models + scoring logic |
| `src/services/milvus_service.py` | Vector database operations |
| `scripts/test_photo_requirements.py` | Synthetic photo generation + guide |
| `tests/test_milvus_integration.py` | Integration tests with photo markers |
| `requirements.txt` | Dependencies (added Milvus, scikit-learn) |

---

## ✅ Summary

You now have:
- ✅ Milvus vector database setup
- ✅ API for storing missing person cases (PIPELINE A)
- ✅ API for searching sightings (PIPELINE B)
- ✅ Composite scoring algorithm
- ✅ Threshold-based matching decisions
- ✅ Synthetic photo generator for testing
- ✅ Integration test suite
- ✅ Clear documentation of photo requirements

**📸 Current Status:** Ready for testing with synthetic photos  
**Next Milestone:** Real photo integration when available
