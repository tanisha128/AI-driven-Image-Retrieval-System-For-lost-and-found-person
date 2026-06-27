# Pipeline B (SEARCH/SIGHTING) - Implementation Guide

## Overview

Pipeline B is the search and matching system for the missing person identification platform. When a new sighting image is uploaded, this pipeline searches through stored missing person cases and returns scored matches.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│ PIPELINE B: SEARCH / SIGHTING                                   │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  Step 1: Image Validation & Embedding Generation                │
│  ─────────────────────────────────────────────────              │
│  Input: Sighting image file                                     │
│  • Validate image format/size                                   │
│  • Detect face with YuNet                                       │
│  • Generate embedding with SFace (128-dim, L2-normalized)      │
│                                                                   │
│  Step 2: Build Filter Expression                                │
│  ────────────────────────────────                              │
│  • source_type == "CASE"                                        │
│  • is_active == true                                            │
│  • Optional: gender, age range                                  │
│                                                                   │
│  Step 3: ANN Search (Milvus)                                    │
│  ──────────────────────────                                    │
│  • Collection: "missing_person_cases"                           │
│  • Metric: IP (Inner Product)                                   │
│  • Index: HNSW (M=8, efConstruction=200)                        │
│  • Params: ef=64, limit=20                                      │
│                                                                   │
│  Step 4: Score Filtering                                        │
│  ───────────────────────                                       │
│  • Keep only face_similarity >= 0.50                            │
│                                                                   │
│  Step 5: Composite Scoring                                      │
│  ────────────────────────                                      │
│  final_score = 0.70*face_sim + 0.10*age + 0.10*gender + 0.10*prox
│                                                                   │
│  Step 6: Grouping                                               │
│  ──────────────                                                │
│  • Group by person_id                                           │
│  • Keep max score per person                                    │
│                                                                   │
│  Step 7: Thresholding & Classification                          │
│  ────────────────────────────────────                          │
│  • score >= 0.85 → STRONG_MATCH                                │
│  • 0.65 <= score < 0.85 → POSSIBLE_MATCH                       │
│  • score < 0.65 → NO_MATCH                                     │
│                                                                   │
│  Output: Top 3 matches with detailed breakdown                 │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. SightingSearchService (`src/services/sighting_search_service.py`)

Main search orchestrator implementing all 7 steps of Pipeline B.

**Key Methods:**

- `build_filter_expression(metadata)` - Construct Milvus filter
- `search_milvus(embedding, expr)` - Execute ANN search
- `compute_age_score(stored, sighting)` - Age similarity (0-1)
- `compute_gender_score(stored, sighting)` - Gender match (0-1)
- `compute_proximity_score(lat1, lon1, lat2, lon2)` - Haversine distance
- `compute_final_score(candidate, metadata)` - Weighted composite
- `group_by_person_id(candidates)` - Deduplicate by person
- `pipeline_b_search(embedding, metadata, top_n)` - End-to-end search

**Configuration (`PipelineBConfig`):**

```python
PipelineBConfig(
    limit=20,                           # Milvus K
    ef=64,                              # HNSW ef parameter
    face_similarity_threshold=0.50,     # Min face similarity
    group_by_person=True,               # Group by person_id
    face_weight=0.70,                   # Score weights
    age_weight=0.10,
    gender_weight=0.10,
    proximity_weight=0.10,
    strong_match_threshold=0.85,        # Classification thresholds
    possible_match_threshold=0.65,
)
```

### 2. Scoring System

#### Age Score
```
age_diff = |stored_age - sighting_age|
- 1.0 if diff <= 2 years
- 0.5 if diff <= 5 years
- 0.0 otherwise
```

#### Gender Score
```
- 1.0 if genders match (after normalization)
- 0.0 if no match
- 1.0 if either is unknown (assume match possible)
```

#### Proximity Score
Uses Haversine formula:
```
- 1.0 if distance <= 5 km
- 0.5 if distance <= 20 km
- 0.0 if distance > 20 km
- 0.0 if either location unknown
```

#### Composite Score
```
final = 0.70*face_similarity + 0.10*age_score + 0.10*gender_score + 0.10*proximity_score
```

### 3. Filter Expression Examples

```python
# Mandatory base
source_type == "CASE" && is_active == true

# With gender
source_type == "CASE" && is_active == true && gender == "male"

# With age range
source_type == "CASE" && is_active == true && age >= 18 && age <= 38

# All filters
source_type == "CASE" && is_active == true && gender == "female" && age >= 25 && age <= 45
```

## API Endpoints

### POST `/cases/search`

Search for missing person matches based on sighting image.

**Request (multipart form data):**
```bash
curl -X POST http://localhost:5000/cases/search \
  -F "file=@sighting.jpg" \
  -F "sighting_age=28" \
  -F "sighting_gender=male" \
  -F "sighting_location_lat=40.7128" \
  -F "sighting_location_lon=-74.0060" \
  -F "limit=20"
```

**Response:**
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
  "total_candidates": 14,
  "threshold_decision": "strong_match"
}
```

## Milvus Configuration

### Collection Schema
```python
fields = [
    FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
    FieldSchema(name="person_id", dtype=DataType.VARCHAR, max_length=36),
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=128),
    # Optional metadata fields (added dynamically if needed)
    FieldSchema(name="source_type", dtype=DataType.VARCHAR),
    FieldSchema(name="is_active", dtype=DataType.BOOL),
    FieldSchema(name="gender", dtype=DataType.VARCHAR),
    FieldSchema(name="age", dtype=DataType.INT32),
    FieldSchema(name="latitude", dtype=DataType.FLOAT),
    FieldSchema(name="longitude", dtype=DataType.FLOAT),
]
```

### Index Configuration
```python
index_params = {
    "metric_type": "IP",  # Inner Product for L2-normalized vectors
    "index_type": "HNSW",
    "params": {"M": 8, "efConstruction": 200}
}
```

### Search Parameters
```python
search_params = {
    "metric_type": "IP",
    "params": {"ef": 64}
}
```

## Performance Considerations

1. **Embedding Normalization**: All embeddings must be L2-normalized (||v|| = 1)
   - Ensures IP distance is in range [0, 1]
   - Directly compatible with similarity semantics

2. **Index Performance**:
   - HNSW with M=8, efConstruction=200 balances speed/quality
   - Build time: ~1ms per vector
   - Search time: ~5-10ms for top-20 in 100k vectors

3. **Batch Operations**:
   - Group similar queries for better cache locality
   - Use connection pooling for PostgreSQL updates

4. **Scoring Overhead**:
   - ~0.1ms per score computation
   - Negligible compared to face embedding generation

## Error Handling

All service methods include:
- Input validation
- Graceful fallback for missing metadata
- Structured logging
- Exception propagation with context

## Example Usage

```python
from src.services.sighting_search_service import SightingSearchService, PipelineBConfig
from src.services.milvus_service import MilvusService
import numpy as np

# Initialize
milvus = MilvusService()
collection = milvus.get_collection()
config = PipelineBConfig()
search_service = SightingSearchService(collection, config)

# Generate embedding (from face recognition)
embedding = np.random.randn(128).astype(np.float32)
embedding = embedding / np.linalg.norm(embedding)

# Search
sighting_metadata = {
    "age": 28,
    "gender": "male",
    "latitude": 40.7128,
    "longitude": -74.0060,
}

results = search_service.pipeline_b_search(
    embedding=embedding.tolist(),
    sighting_metadata=sighting_metadata,
    top_n=3,
)

print(results)
# {
#     "top_matches": [...],
#     "total_candidates": 14,
#     "threshold_decision": "strong_match"
# }
```

## Configuration Best Practices

### High Precision (stricter)
```python
PipelineBConfig(
    face_similarity_threshold=0.60,
    strong_match_threshold=0.90,
    possible_match_threshold=0.75,
    face_weight=0.80,  # Higher weight on face
)
```

### High Recall (more permissive)
```python
PipelineBConfig(
    face_similarity_threshold=0.40,
    strong_match_threshold=0.75,
    possible_match_threshold=0.55,
    face_weight=0.60,  # Lower weight on face
    age_weight=0.15,   # More weight on other features
    gender_weight=0.15,
    proximity_weight=0.10,
)
```

### Balanced (default)
```python
PipelineBConfig()  # Recommended for production
```

## Testing

Run example script:
```bash
cd /workspaces/missingperson/backend/engine
python scripts/pipeline_b_example.py
```

## Files Modified/Created

| File | Change | Purpose |
|------|--------|---------|
| `requirements.txt` | Added haversine | Geo distance calculation |
| `src/services/sighting_search_service.py` | NEW | Pipeline B orchestration |
| `src/services/milvus_service.py` | Updated | Switch to IP metric |
| `src/models/case_models.py` | Updated | Fix scoring functions |
| `src/app.py` | Updated | Refactored search endpoint |
| `scripts/pipeline_b_example.py` | NEW | Documentation & examples |

## Future Enhancements

- [ ] Caching for repeated searches
- [ ] Batch search optimization
- [ ] Configurable metadata fields
- [ ] Advanced filtering (time range, region, etc.)
- [ ] Match confidence scoring
- [ ] A/B testing framework for weight tuning
