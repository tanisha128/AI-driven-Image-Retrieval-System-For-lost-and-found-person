# Pipeline C — Post-Match Intelligence Layer

Pipeline C takes raw ANN candidates (Pipeline B output) and produces:

- Composite score (face/age/gender/proximity)
- Identity resolution (group by `person_id`, keep best)
- Decision label: `STRONG_MATCH` / `POSSIBLE_MATCH` / `NO_MATCH`
- Case linking persistence: `case_matches`
- Alerting (simulated via logs)

## API

### POST `/api/pipeline-c/process`

This endpoint is implemented as a Flask route and mounted into the existing FastAPI server.

**Request**

```json
{
  "sighting_id": "SIGHTING-2026-0001",
  "candidates": [
    {
      "person_id": "550e8400-e29b-41d4-a716-446655440000",
      "face_similarity": 0.82,
      "age": 25,
      "gender": "male",
      "lat": 19.07,
      "lng": 72.87
    },
    {
      "person_id": "550e8400-e29b-41d4-a716-446655440000",
      "face_similarity": 0.79,
      "age": 26,
      "gender": "male",
      "lat": 19.05,
      "lng": 72.85
    }
  ],
  "input_metadata": {
    "age": 26,
    "gender": "male",
    "lat": 19.08,
    "lng": 72.88
  }
}
```

**Response**

```json
{
  "top_matches": [
    {
      "person_id": "550e8400-e29b-41d4-a716-446655440000",
      "score": 0.874,
      "label": "STRONG_MATCH",
      "status": "confirmed"
    }
  ],
  "summary": {
    "strong": 1,
    "possible": 0,
    "rejected": 0
  }
}
```

Notes:
- Only `STRONG_MATCH` and `POSSIBLE_MATCH` appear in `top_matches`.
- `NO_MATCH` is counted in `summary.rejected` but not persisted.

## Database schema

Pipeline C persists matches into `case_matches`.

### SQL (PostgreSQL)

```sql
CREATE TABLE IF NOT EXISTS case_matches (
  id UUID PRIMARY KEY,
  person_id UUID NOT NULL REFERENCES persons(person_id),
  sighting_id TEXT NOT NULL,
  score DOUBLE PRECISION NOT NULL,
  status match_status_enum NOT NULL DEFAULT 'pending',
  created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_case_matches_person ON case_matches(person_id);
CREATE INDEX IF NOT EXISTS idx_case_matches_sighting ON case_matches(sighting_id);
CREATE INDEX IF NOT EXISTS idx_case_matches_status ON case_matches(status);
CREATE INDEX IF NOT EXISTS idx_case_matches_created_at ON case_matches(created_at);
```

### Status rules

- `STRONG_MATCH` → insert with `status='confirmed'`
- `POSSIBLE_MATCH` → insert with `status='pending'`
- `NO_MATCH` → do not insert
