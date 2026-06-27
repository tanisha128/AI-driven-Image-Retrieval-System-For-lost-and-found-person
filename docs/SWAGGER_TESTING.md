# Pipeline B - Swagger API Testing Guide

## Quick Start

### 1. Start the API Server

**Option A: Using the startup script**
```bash
chmod +x start_server.sh
./start_server.sh
```

**Option B: Direct uvicorn command**
```bash
cd /workspaces/missingperson/backend/engine
uvicorn src.app:app --host 0.0.0.0 --port 8000 --reload
```

**Option C: Docker-compose (if available)**
```bash
docker-compose -f config/docker-compose.yml up
```

### 2. Access Swagger UI

Once the server is running:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

---

## Testing Pipeline B in Swagger

### Step 1: Check Health

1. Open http://localhost:8000/docs
2. Click on **GET /health**
3. Click **"Try it out"**
4. Click **"Execute"**

Expected response:
```json
{
  "status": "ok"
}
```

---

### Step 2: Initialize Milvus Collection

1. In Swagger UI, find **POST /milvus/init**
2. Click **"Try it out"**
3. Set `force` to `false` (unless you want to recreate collection)
4. Click **"Execute"**

Expected response:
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

---

### Step 3: Store Missing Person Case (Pipeline A)

This is required before testing Pipeline B search.

1. Find **POST /cases/store**
2. Click **"Try it out"**
3. Fill in the form:
   - **file**: Upload an image of a person's face (JPG/PNG)
   - **first_name**: John
   - **last_name**: Doe
   - **age**: 28
   - **gender**: M (or male)
   - **location_lat**: 40.7128
   - **location_lon**: -74.0060
   - **location_name**: New York City
   - **description**: Brown hair, blue eyes

4. Click **"Execute"**

Expected response:
```json
{
  "ok": true,
  "message": "Person 550e8400-e29b-41d4-a716-446655440000 stored successfully",
  "person_id": "550e8400-e29b-41d4-a716-446655440000",
  "embedding_id": 0,
  "milvus_id": 123456
}
```

**Store at least 3-5 cases before testing search.**

---

### Step 4: Search Sighting Against Cases (Pipeline B) ⭐

This is the main Pipeline B endpoint.

1. Find **POST /cases/search**
2. Click **"Try it out"**
3. Fill in the form:
   - **file**: Upload a sighting image (similar to stored cases)
   - **sighting_age**: 28
   - **sighting_gender**: M
   - **sighting_location_lat**: 40.7128
   - **sighting_location_lon**: -74.0060
   - **limit**: 20 (max results to process)

4. Click **"Execute"**

Expected response (when matches found):
```json
{
  "ok": true,
  "top_matches": [
    {
      "person_id": "550e8400-e29b-41d4-a716-446655440000",
      "score": 0.9160,
      "label": "STRONG_MATCH",
      "face_similarity": 0.8800,
      "age_score": 1.0,
      "gender_score": 1.0,
      "proximity_score": 1.0
    },
    {
      "person_id": "550e8400-e29b-41d4-a716-446655440001",
      "score": 0.7620,
      "label": "POSSIBLE_MATCH",
      "face_similarity": 0.6600,
      "age_score": 1.0,
      "gender_score": 1.0,
      "proximity_score": 1.0
    }
  ],
  "total_candidates": 5,
  "threshold_decision": "strong_match"
}
```

---

### Step 5: View Database Info

1. Find **GET /cases/info**
2. Click **"Try it out"**
3. Click **"Execute"**

This shows:
- Total stored cases
- All case records in Milvus

---

## Understanding Pipeline B Response

### Match Labels

| Label | Score Range | Meaning | Action |
|-------|------------|---------|--------|
| **STRONG_MATCH** | ≥ 0.85 | High confidence match | Auto-alert officials |
| **POSSIBLE_MATCH** | 0.65 - 0.84 | Moderate confidence | Manual review needed |
| **NO_MATCH** | < 0.65 | Low confidence | Log but don't alert |

### Score Breakdown

```
Score = 0.70 * face_similarity + 0.10 * age_score + 0.10 * gender_score + 0.10 * proximity_score

Example:
- face_similarity = 0.88 (from Milvus IP distance)
- age_score = 1.0 (age diff ≤ 2 years)
- gender_score = 1.0 (genders match)
- proximity_score = 0.5 (distance 5-20 km)

= 0.70*0.88 + 0.10*1.0 + 0.10*1.0 + 0.10*0.5
= 0.616 + 0.10 + 0.10 + 0.05
= 0.906 ✓ STRONG_MATCH
```

---

## Testing Scenarios

### Scenario 1: Perfect Match
- Store a case with image "person_A.jpg"
- Search with same image "person_A.jpg"
- **Expected**: STRONG_MATCH (score ≈ 0.95-1.0)

### Scenario 2: Similar Face, Different Age
- Store: 25-year-old male
- Search: Similar face, but 35 years old
- **Expected**: POSSIBLE_MATCH (face match but low age score)

### Scenario 3: Different Face, Same Metadata
- Store: Person A (male, 28, NYC)
- Search: Person B (male, 28, NYC) - different face
- **Expected**: NO_MATCH or POSSIBLE_MATCH (low face score)

### Scenario 4: Location Proximity
- Store: Case at 40.7128, -74.0060 (NYC)
- Search: 10km away (New Jersey area)
- **Expected**: Score includes 0.5 proximity bonus

---

## Troubleshooting

### Issue: "No face detected in image"
- **Cause**: Image doesn't contain a clear face
- **Fix**: Use a photo with a clear frontal face

### Issue: "Milvus connection failed"
- **Cause**: Milvus not running
- **Fix**: Start Milvus:
  ```bash
  docker-compose -f config/docker-compose.yml up
  ```

### Issue: "Collection does not exist"
- **Cause**: Forgot to call /milvus/init first
- **Fix**: Call **POST /milvus/init** before storing cases

### Issue: No matches returned
- **Cause**: No cases stored yet
- **Fix**: Store at least 3-5 cases using **POST /cases/store** first

### Issue: "Haversine import error"
- **Cause**: Missing dependency
- **Fix**: Install dependencies:
  ```bash
  pip install -r requirements.txt
  ```

---

## Advanced Testing

### Using cURL

**Test Pipeline B search:**
```bash
curl -X POST http://localhost:8000/cases/search \
  -F "file=@sighting.jpg" \
  -F "sighting_age=28" \
  -F "sighting_gender=male" \
  -F "sighting_location_lat=40.7128" \
  -F "sighting_location_lon=-74.0060" \
  -F "limit=20"
```

### Using Python

```python
import requests

# Upload sighting image
with open("sighting.jpg", "rb") as f:
    files = {"file": f}
    data = {
        "sighting_age": 28,
        "sighting_gender": "male",
        "sighting_location_lat": 40.7128,
        "sighting_location_lon": -74.0060,
        "limit": 20,
    }
    response = requests.post(
        "http://localhost:8000/cases/search",
        files=files,
        data=data
    )
    print(response.json())
```

### Using JavaScript/Fetch

```javascript
const formData = new FormData();
formData.append("file", document.getElementById("fileInput").files[0]);
formData.append("sighting_age", 28);
formData.append("sighting_gender", "male");
formData.append("sighting_location_lat", 40.7128);
formData.append("sighting_location_lon", -74.0060);

const response = await fetch("http://localhost:8000/cases/search", {
    method: "POST",
    body: formData,
});

const results = await response.json();
console.log(results);
```

---

## Performance Notes

- **Image upload + face detection + embedding**: ~500ms
- **Milvus ANN search**: ~10-50ms
- **Scoring + grouping**: ~5-10ms
- **Total latency**: ~500-600ms per search

---

## Next Steps

After testing in Swagger:

1. ✅ Verify Pipeline B search works
2. ✅ Check match scores make sense
3. ✅ Test with different metadata combinations
4. ✅ Integrate into frontend/UI
5. ✅ Set up real-time sighting alerts
6. ✅ Implement match confirmation workflow

---

## Endpoints Summary

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Health check |
| POST | `/milvus/init` | Initialize Milvus collection |
| POST | `/cases/store` | Store missing person case (Pipeline A) |
| **POST** | **`/cases/search`** | **Search sighting (Pipeline B)** ⭐ |
| GET | `/cases/info` | Get all stored cases |
| POST | `/face-detection/yunet` | Face detection only |
| POST | `/face-recognition/sface` | Face embedding only |
| POST | `/upload/multipart` | Image validation |

---

## Pipeline B Flow Diagram

```
┌─────────────────────┐
│  Sighting Image     │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ 1. Validate Image   │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ 2. Detect Face      │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ 3. Get Embedding    │ ◄── SFace (128-dim, L2-normalized)
└──────────┬──────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│ 4. Build Filter Expression              │
│    (source_type, is_active, metadata)   │
└──────────┬──────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│ 5. ANN Search (Milvus)                  │
│    Metric: IP, K=20, ef=64              │
└──────────┬──────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│ 6. Score Filtering (face_sim >= 0.50)   │
└──────────┬──────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│ 7. Composite Scoring                    │
│    70% face + 10% age + 10% gender +   │
│    10% proximity                        │
└──────────┬──────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│ 8. Group by Person (keep max)           │
└──────────┬──────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│ 9. Classify Matches                     │
│    >= 0.85: STRONG_MATCH                │
│    0.65-0.84: POSSIBLE_MATCH            │
│    < 0.65: NO_MATCH                     │
└──────────┬──────────────────────────────┘
           │
           ▼
┌─────────────────────────────────────────┐
│ 10. Return Top 3 Matches                │
│     With full score breakdown           │
└─────────────────────────────────────────┘
```
