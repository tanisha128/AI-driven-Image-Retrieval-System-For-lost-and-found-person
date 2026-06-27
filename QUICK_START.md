# 🚀 Pipeline B - Quick Start Guide

## System Overview

```
┌─────────────────────────────────────┐
│        FastAPI Application          │
│  (faces, cases, search endpoints)   │
└────────────┬────────────────────────┘
             │
    ┌────────┼────────┬────────────┐
    │        │        │            │
    v        v        v            v
┌────────┐ ┌──────────┐ ┌────────┐ ┌────────┐
│ YuNet  │ │ SFace    │ │Milvus  │ │ PostSQL│
│ (Face  │ │(Face     │ │(Vector │ │(Relat.)│
│ Detect)│ │Recognit.)│ │ DB)    │ │ DB)    │
└────────┘ └──────────┘ └────────┘ └────────┘
```

## Required: Ports Open

- **8000** - FastAPI Server
- **19530** - Milvus Vector DB  
- **5432** - PostgreSQL
- **9000/9001** - MinIO (storage)
- **2379** - etcd (Milvus dependency)

## Step-by-Step Startup

### 1️⃣ Start Docker Containers (if not running)

```bash
bash restart_docker.sh
```

Wait for output:
```
✅ Docker infrastructure ready!
```

### 2️⃣ Start FastAPI Server

**NEW APPROACH - Use the full startup script:**

```bash
bash full_startup.sh
```

This will:
- ✅ Kill any process on port 8000
- ✅ Verify Docker is running
- ✅ Start the server without `--reload` (more stable)
- ✅ Show you all connection info

**Alternative (manual start):**

```bash
# Kill any existing process
pkill -f "uvicorn" || true

# Wait a moment
sleep 2

# Start without reload (reload can cause issues in containers)
python -m uvicorn src.app:app --host 0.0.0.0 --port 8000
```

### 3️⃣ Verify Server is Running

Open browser: **http://localhost:8000/docs**

You should see Swagger UI with all endpoints listed.

### 4️⃣ Check System Health

In Swagger UI, call: **`GET /health`**

Expected response:
```json
{
  "status": "ok",
  "services": {
    "api": "running",
    "milvus": "inactive",
    "postgres": "ready"
  },
  "message": "Services initializing..."
}
```

(Milvus shows "inactive" until you call `/milvus/init`)

## Testing Sequence

### Test 1: Initialize Milvus

**Endpoint**: `POST /milvus/init`

*No parameters needed*

Expected response (200 OK):
```json
{
  "ok": true,
  "message": "Milvus collection initialized",
  "collection_name": "missing_person_cases",
  "schema": {
    "fields": [
      "id (auto-pk)",
      "person_id",
      "embedding (128-dim)"
    ]
  }
}
```

### Test 2: Store a Test Case (Pipeline A - STORE)

**Endpoint**: `POST /cases/store`

*Required:* A photo file with person info

**Parameters:**
- `file` - Image file (JPG/PNG)
- `person_id` - Unique ID (e.g., "person_001")
- `first_name` - First name
- `last_name` - Last name
- `age` - Age (optional, for scoring)
- `gender` - Gender: "male", "female", or "other" (optional)
- `location_lat` - Latitude (optional)
- `location_lon` - Longitude (optional)

**In Swagger UI:**
1. Click "POST /cases/store"
2. Click "Try it out"
3. Upload a face photo
4. Fill in person details
5. Click "Execute"

Expected response (200 OK):
```json
{
  "ok": true,
  "message": "Case stored successfully",
  "person_id": "person_001",
  "location_name": "Unknown",
  "milvus_id": 1
}
```

### Test 3: Search Against Stored Cases (Pipeline B - SEARCH)

**Endpoint**: `POST /cases/search`

*Required:* A different photo (sighting image)

**Parameters:**
- `file` - Sighting photo
- `sighting_age` - Apparent age (optional)
- `sighting_gender` - Apparent gender (optional)
- `sighting_location_lat` - Sighting latitude (optional)
- `sighting_location_lon` - Sighting longitude (optional)

**In Swagger UI:**
1. Click "POST /cases/search"
2. Click "Try it out"
3. Upload a sighting photo (ideally of same person as test case)
4. Fill in sighting details
5. Click "Execute"

Expected response (200 OK - if match found):
```json
{
  "ok": true,
  "top_matches": [
    {
      "person_id": "person_001",
      "score": 0.87,
      "label": "STRONG_MATCH",
      "face_similarity": 0.88,
      "age_score": 1.0,
      "gender_score": 1.0,
      "proximity_score": 0.5
    }
  ],
  "total_candidates": 1,
  "threshold_decision": "strong_match"
}
```

## Thresholds & Labels

| Score Range | Label | Action |
|------------|-------|--------|
| ≥ 0.85 | `STRONG_MATCH` | 🚨 Auto-alert |
| 0.65 - 0.84 | `POSSIBLE_MATCH` | 👁️ Manual review |
| < 0.65 | `NO_MATCH` | 📝 Logged only |

## Troubleshooting

### Error: "Address already in use"
```bash
# Kill process on port 8000
pkill -f "uvicorn" || lsof -ti :8000 | xargs kill -9
sleep 2
bash full_startup.sh
```

### Error: "Fail connecting to server on localhost:19530"
```bash
# Milvus not ready - wait and try again
sleep 30
# Or restart Docker
bash restart_docker.sh
```

### Error: "Database connection refused"
```bash
# PostgreSQL not ready
docker ps  # Check if postgres container is running
docker logs engine-postgres  # Check logs
```

### Server won't start at all
```bash
# Check for Python syntax errors
python -m py_compile src/app.py

# Check for import errors
python -c "from src.app import app"

# View full error
python -m uvicorn src.app:app 2>&1 | tail -50
```

## Success Indicators

✅ **Server is ready when:**
- Can access http://localhost:8000/docs
- GET /health returns 200 OK
- Can see all endpoints in Swagger UI

✅ **Milvus is ready when:**
- POST /milvus/init returns 200 OK
- Collection created message shown

✅ **System is working when:**
- Can store cases via POST /cases/store
- Can search with POST /cases/search
- Matches returned with scores

## Key Files

- **Full startup**: `full_startup.sh` - Complete startup with all checks
- **Docker restart**: `restart_docker.sh` - Clean Docker restart
- **Configuration**: `.env` - Environment variables
- **App code**: `src/app.py` - Main FastAPI application
- **Services**: `src/services/` - Milvus & search services
- **Documentation**: Full guides in `docs/` folder

## Need Help?

Check the comprehensive troubleshooting guide: [TROUBLESHOOTING.md](./TROUBLESHOOTING.md)
