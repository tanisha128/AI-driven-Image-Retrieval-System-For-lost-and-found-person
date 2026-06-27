"""Example usage for Pipeline C endpoint.

Run the server (uvicorn) and then:
  python scripts/pipeline_c_example.py

This demonstrates the request format expected by:
  POST /api/pipeline-c/process
"""

from __future__ import annotations

import json

import httpx


def main() -> None:
    payload = {
        "sighting_id": "SIGHTING-2026-0001",
        "candidates": [
            {
                "person_id": "550e8400-e29b-41d4-a716-446655440000",
                "face_similarity": 0.82,
                "age": 25,
                "gender": "male",
                "lat": 19.07,
                "lng": 72.87,
            },
            {
                "person_id": "550e8400-e29b-41d4-a716-446655440001",
                "face_similarity": 0.70,
                "age": 34,
                "gender": "male",
                "lat": 18.95,
                "lng": 72.82,
            },
        ],
        "input_metadata": {"age": 26, "gender": "male", "lat": 19.08, "lng": 72.88},
    }

    with httpx.Client(timeout=10.0) as client:
        resp = client.post("http://localhost:8000/api/pipeline-c/process", json=payload)
        resp.raise_for_status()
        print(json.dumps(resp.json(), indent=2))


if __name__ == "__main__":
    main()
