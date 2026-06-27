# 🚀 Step-by-Step: How to Test the Fix

## What Was Fixed ✅

The Milvus connection wasn't being established before methods tried to use it. Now:
- ✅ Every method ensures connection is active first
- ✅ Retry logic handles slow Docker initialization (up to 45s wait)
- ✅ Proper connection state checking using PyMilvus `connections.has_connection()`

## Step 1: Verify the Fix (Optional)

```bash
cd /workspaces/missingperson/backend/engine
bash test_fixes.sh
```

Expected output:
```
✅ Syntax OK
✅ Imports OK
✅ MilvusService created (lazy initialization)
✅ Connection method is ready
================================
✅ All tests passed!
```

## Step 2: Start the Full System

```bash
bash full_startup.sh
```

This will:
- Start/restart Docker containers
- Free port 8000 (kill old processes)
- Start FastAPI server
- Show you all connection information

Expected final output:
```
INFO:     Started server process [50611]
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

## Step 3: Verify Server is Running

Open browser: **http://localhost:8000/docs**

You should see Swagger UI with all endpoints listed.

## Step 4: Test the Connection (In Swagger UI)

### Test 4a: Health Check

1. Click `GET /health`
2. Click "Try it out"
3. Click "Execute"

Expected response (200 OK):
```json
{
  "status": "ok",
  "services": {
    "api": "running",
    "milvus": "not_connected",
    "postgres": "ready"
  },
  "message": "Services initializing..."
}
```

### Test 4b: Initialize Milvus ⭐ THIS IS THE KEY TEST

1. Click `POST /milvus/init`
2. Click "Try it out"
3. Leave `force=false` (default)
4. Click "Execute"

**Expected response (200 OK):**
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

**⚠️ If you get 500 error:**

The error message should now be different from before. If you still see:
```
"should create connection first"
```

Then the fix didn't apply. Make sure you:
1. ✅ Saved all files after changes
2. ✅ All Docker containers are running
3. ✅ Restarted the FastAPI server

**Retry 4b after a brief wait** (Milvus may need 10-30 seconds to fully initialize)

## Step 5: Store a Test Case (Pipeline A)

Once `/milvus/init` succeeds:

1. Click `POST /cases/store`
2. Click "Try it out"
3. Upload a face image
4. Fill in:
   - `person_id`: "person_001"
   - `first_name`: "John"
   - `last_name`: "Doe"
   - `age`: 35
   - `gender`: "male"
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

## Step 6: Search for a Match (Pipeline B)

1. Click `POST /cases/search`
2. Click "Try it out"
3. Upload a similar face image (ideally same person)
4. Fill in sighting details (optional)
5. Click "Execute"

Expected response (200 OK):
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

If no matches found:
```json
{
  "ok": true,
  "top_matches": [],
  "total_candidates": 0,
  "threshold_decision": "no_match"
}
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `/milvus/init` returns 500 error | Wait 30 seconds (Milvus initialization) then try again |
| "Address already in use" | `bash full_startup.sh` handles this automatically |
| Server won't start | Check `.env` file exists: `cat .env` |
| "connection refused" on localhost:19530 | Docker containers not running: `bash restart_docker.sh` |
| API responds with 404 | Open correct URL: http://localhost:8000/docs |

## Success Indicators ✅

- [x] `GET /health` returns 200
- [x] `POST /milvus/init` returns 200 (not 500)
- [x] `POST /cases/store` succeeds
- [x] `POST /cases/search` returns results

## Key Changes Made

1. **`src/services/milvus_service.py`**:
   - ✅ `_ensure_connected()` now properly manages connection state
   - ✅ All methods call `_ensure_connected()` before using collections
   - ✅ Retry logic with exponential backoff (up to 45s total)

2. **`src/app.py`**:
   - ✅ `/health` endpoint won't crash
   - ✅ Proper startup sequence

## Documentation Files

- **CONNECTION_FIX.md** - Technical root cause analysis
- **QUICK_START.md** - Testing guide
- **TROUBLESHOOTING.md** - Issue solutions
- **test_fixes.sh** - Verification script

## Done! 🎉

Once all steps work, you have a fully functional Pipeline B system:
- ✅ Face detection (YuNet)
- ✅ Face recognition (SFace)
- ✅ Vector search (Milvus)
- ✅ Composite scoring (7 stages)
- ✅ PostgreSQL integration

Next, test your real use case with actual missing person images!
