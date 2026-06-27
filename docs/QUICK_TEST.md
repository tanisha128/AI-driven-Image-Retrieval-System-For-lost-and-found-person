# Pipeline B - Quick Testing Reference

## ⚡ Quick Start (5 Minutes)

### 1. Start Server
```bash
cd /workspaces/missingperson/backend/engine
chmod +x start_server.sh
./start_server.sh

# OR directly:
uvicorn src.app:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Open Swagger UI
Navigate to: **http://localhost:8000/docs**

### 3. Initialize Milvus
```
POST /milvus/init
- force: false
```

### 4. Store Test Cases
Upload 3-5 images using **POST /cases/store** with different people

### 5. Test Search
Upload a sighting image to **POST /cases/search**

---

## 📡 cURL Tests

### Test 1: Health Check
```bash
curl -X GET http://localhost:8000/health
```

Response:
```json
{"status": "ok"}
```

---

### Test 2: Initialize Milvus
```bash
curl -X POST http://localhost:8000/milvus/init
```

---

### Test 3: Store a Case (Pipeline A)
```bash
curl -X POST http://localhost:8000/cases/store \
  -F "file=@/path/to/image.jpg" \
  -F "first_name=John" \
  -F "last_name=Doe" \
  -F "age=28" \
  -F "gender=M" \
  -F "location_lat=40.7128" \
  -F "location_lon=-74.0060" \
  -F "location_name=New York City"
```

Response:
```json
{
  "ok": true,
  "message": "Person 550e8400-e29b-41d4-a716-446655440000 stored successfully",
  "person_id": "550e8400-e29b-41d4-a716-446655440000",
  "embedding_id": 0,
  "milvus_id": 123456
}
```

---

### Test 4: Search Sighting (Pipeline B) ⭐
```bash
curl -X POST http://localhost:8000/cases/search \
  -F "file=@/path/to/sighting.jpg" \
  -F "sighting_age=28" \
  -F "sighting_gender=M" \
  -F "sighting_location_lat=40.7128" \
  -F "sighting_location_lon=-74.0060" \
  -F "limit=20"
```

Response example:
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
    }
  ],
  "total_candidates": 5,
  "threshold_decision": "strong_match"
}
```

---

### Test 5: Get Database Info
```bash
curl -X GET http://localhost:8000/cases/info
```

---

## 🧪 Test Scenarios

### Scenario A: Perfect Match
**Setup:**
- Store image with: John Doe, 28, M, NYC (40.7128, -74.0060)
- Search with: Same image, 28, M, NYC location

**Expected:**
- `label`: "STRONG_MATCH"
- `score`: ≥ 0.90
- `face_similarity`: ≥ 0.85

---

### Scenario B: Partial Match (Age Mismatch)
**Setup:**
- Store image with: Jane Smith, 25, F
- Search with: Similar face, 35, F (10 years different)

**Expected:**
- `label`: "POSSIBLE_MATCH"
- `score`: 0.65-0.84
- `age_score`: 0.0 (>5 year difference)

---

### Scenario C: Location Proximity
**Setup:**
- Store image with: Bob Johnson, 30, M, NYC (40.7128, -74.0060)
- Search with: Same person, different location: 40.7580, -73.9855 (≈5 km away)

**Expected:**
- `proximity_score`: 1.0 (within 5km)
- Higher overall score due to proximity

---

### Scenario D: Gender Mismatch
**Setup:**
- Store image with: Alice, 28, F
- Search with: Similar face, but marked as M

**Expected:**
- `label`: "POSSIBLE_MATCH"
- `gender_score`: 0.0
- Reduced overall score

---

### Scenario E: No Match
**Setup:**
- Store images of 5 different people
- Search with: Completely different person

**Expected:**
- `label`: "NO_MATCH" or empty results
- `score`: < 0.65

---

## 📊 Understanding Scores

### Face Similarity Score
- Source: Inner Product distance from Milvus
- Range: 0.0 to 1.0
- Higher = more similar faces
- Threshold: Must be ≥ 0.50 to appear in results

### Age Score
- **1.0**: Age difference ≤ 2 years
- **0.5**: Age difference 3-5 years
- **0.0**: Age difference > 5 years

### Gender Score
- **1.0**: Genders match
- **1.0**: Either gender unknown (assume possible)
- **0.0**: Genders don't match

### Proximity Score
- **1.0**: Distance ≤ 5 km
- **0.5**: Distance 5-20 km
- **0.0**: Distance > 20 km or location unknown

### Composite Score
Formula: `0.70*face + 0.10*age + 0.10*gender + 0.10*prox`

**Examples:**
- All perfect match: 0.70 + 0.10 + 0.10 + 0.10 = **1.0**
- Good face, no age/gender: 0.70*0.85 + 0 + 0 + 0.10 = **0.705**
- Great face, far away: 0.70*0.90 + 0.10 + 0.10 + 0 = **0.83**

---

## 🐛 Debugging

### No Matches Returned
**Check:**
1. [ ] Did you initialize Milvus? `/milvus/init`
2. [ ] Did you store any cases? `/cases/store` (at least 3)
3. [ ] Is the search image valid and contains a face?

**Fix:**
```bash
# Check how many cases are stored
curl http://localhost:8000/cases/info

# Reinitialize if needed
curl -X POST http://localhost:8000/milvus/init?force=true
```

---

### Wrong Scores
**Check:**
1. [ ] Age tolerance is set correctly (default ±10 years)
2. [ ] Proximity scores are calculated correctly
3. [ ] All weights sum to 1.0 (0.70 + 0.10 + 0.10 + 0.10)

**Debug:**
- Manually calculate expected score
- Check individual component scores
- Verify face_similarity is >= 0.50

---

### Server Won't Start
**Check error message:**

| Error | Fix |
|-------|-----|
| "Module not found" | `pip install -r requirements.txt` |
| "Milvus connection refused" | Start Milvus: `docker-compose up` |
| "Port already in use" | Use different port: `--port 8001` |
| "Import error from app" | Check Python syntax: `python -m py_compile src/app.py` |

---

## 🧩 Swagger UI Tips

### Toggle Request/Response View
- Click **"Try it out"** button
- Request fields appear
- Fill in and click **"Execute"**
- Response shows below

### View Examples
- Click the endpoint name to see full documentation
- Scroll down to see "Try it out" section

### Request Body vs Form Data
- **JSON Body**: Use for `/upload/base64` (Content-Type: application/json)
- **Form Data**: Use for `/cases/store`, `/cases/search` (multipart/form-data)

### File Upload
- Click browse button next to `file` field
- Select image from your computer
- File is automatically encoded

### Copy Response
- Click the response body
- Use browser's developer tools to inspect
- Or pipe to `jq` for pretty JSON

---

## 📈 Performance Targets

| Operation | Target | Notes |
|-----------|--------|-------|
| Image upload | < 100ms | Network dependent |
| Face detection | 100-200ms | YuNet model |
| Face embedding | 200-300ms | SFace model |
| Milvus search | 10-50ms | 100k vectors |
| Scoring | 2-5ms | Python loops |
| **Total** | **~500-600ms** | Per search |

---

## ✅ Testing Checklist

Before deployment, verify:

- [ ] `/health` returns `{"status": "ok"}`
- [ ] `/milvus/init` creates collection
- [ ] `/cases/store` accepts face image with metadata
- [ ] `/cases/search` returns matches with scores
- [ ] Match labels are correct (STRONG/POSSIBLE/NO_MATCH)
- [ ] Scores are in valid range (0.0-1.0)
- [ ] Age score calculated correctly
- [ ] Gender score calculated correctly
- [ ] Proximity score calculated correctly
- [ ] Results sorted by score (highest first)
- [ ] Top 3 matches returned
- [ ] No face images skip gracefully
- [ ] Milvus errors handled properly
- [ ] Response times acceptable

---

## 📚 Further Reading

- [PIPELINE_B.md](./PIPELINE_B.md) - Full technical documentation
- [SWAGGER_TESTING.md](./SWAGGER_TESTING.md) - Complete testing guide
- [pipeline_b_example.py](../scripts/pipeline_b_example.py) - Code examples
- [sighting_search_service.py](../src/services/sighting_search_service.py) - Implementation

---

## 🎬 Quick Recording Steps

Want to record a demo video?

1. Start server with `start_server.sh`
2. Open Swagger UI in browser
3. Screenshot/record these steps:
   ```
   1. POST /milvus/init (show collection created)
   2. POST /cases/store x5 (store test cases)
   3. GET /cases/info (show 5 cases stored)
   4. POST /cases/search (upload sighting image)
   5. Show results with STRONG_MATCH, score >0.85
   ```

**Total time**: ~2 minutes

---

## 🆘 Questions?

Refer to:
- **Architecture questions**: Read [PIPELINE_B.md](./PIPELINE_B.md)
- **API questions**: Open [SWAGGER_TESTING.md](./SWAGGER_TESTING.md)
- **Code questions**: Check [sighting_search_service.py](../src/services/sighting_search_service.py) comments
- **Examples**: Run `python scripts/pipeline_b_example.py`
