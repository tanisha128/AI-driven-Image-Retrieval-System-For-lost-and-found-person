from __future__ import annotations

import logging
from dataclasses import asdict

import pytest

from src.pipeline_c.api import create_pipeline_c_app
from src.pipeline_c.decision_engine import classify_score
from src.pipeline_c.scoring import score_candidate


@pytest.fixture()
def flask_client():
    app = create_pipeline_c_app()
    app.config.update(TESTING=True)
    return app.test_client()


def test_composite_scoring_calculations_match_spec() -> None:
    payload = {
        "candidates": [
            {
                "person_id": "p1",
                "face_similarity": 0.90,
                "age": 25,
                "gender": "male",
                "lat": 19.07,
                "lng": 72.87,
            },
            {
                "person_id": "p1",
                "face_similarity": 0.85,
                "age": 25,
                "gender": "male",
                "lat": 19.07,
                "lng": 72.87,
            },
            {
                "person_id": "p2",
                "face_similarity": 0.70,
                "age": 40,
                "gender": "female",
                "lat": 28.61,
                "lng": 77.20,
            },
            {
                "person_id": "p3",
                "face_similarity": 0.55,
                "age": 30,
                "gender": "male",
                "lat": 19.20,
                "lng": 72.90,
            },
        ],
        "input_metadata": {"age": 26, "gender": "male", "lat": 19.08, "lng": 72.88},
    }

    # Candidate 1 (p1, face=0.90)
    b1 = score_candidate(payload["candidates"][0], payload["input_metadata"])
    assert b1.age_score == 1.0
    assert b1.gender_score == 1.0
    assert b1.proximity_score == 1.0
    assert b1.final_score == pytest.approx(0.93, abs=1e-4)

    # Candidate 2 (p1, face=0.85)
    b2 = score_candidate(payload["candidates"][1], payload["input_metadata"])
    assert b2.final_score == pytest.approx(0.895, abs=1e-4)

    # Candidate 3 (p2)
    b3 = score_candidate(payload["candidates"][2], payload["input_metadata"])
    assert b3.age_score == 0.0
    assert b3.gender_score == 0.0
    assert b3.proximity_score == 0.0
    assert b3.final_score == pytest.approx(0.49, abs=1e-4)

    # Candidate 4 (p3)
    b4 = score_candidate(payload["candidates"][3], payload["input_metadata"])
    assert b4.age_score == 0.5
    assert b4.gender_score == 1.0
    assert b4.proximity_score == 0.5
    assert b4.final_score == pytest.approx(0.585, abs=1e-4)


def test_threshold_classification_boundaries() -> None:
    assert classify_score(0.85).label == "STRONG_MATCH"
    assert classify_score(0.8499).label == "POSSIBLE_MATCH"
    assert classify_score(0.65).label == "POSSIBLE_MATCH"
    assert classify_score(0.6499).label == "NO_MATCH"


def test_identity_grouping_keeps_best_person_score(monkeypatch, flask_client) -> None:
    stored: list[dict] = []

    # Mock DB persistence so non-UUID person_ids don't break the test
    def fake_create_case_matches(self, records):
        _ = self
        stored.extend([asdict(r) for r in records])
        return ["fake-id" for _ in records]

    monkeypatch.setattr(
        "src.pipeline_c.case_service.CaseMatchService.create_case_matches",
        fake_create_case_matches,
    )

    payload = {
        "sighting_id": "S-1",
        "candidates": [
            {"person_id": "p1", "face_similarity": 0.90, "age": 25, "gender": "male", "lat": 19.07, "lng": 72.87},
            {"person_id": "p1", "face_similarity": 0.85, "age": 25, "gender": "male", "lat": 19.07, "lng": 72.87},
            {"person_id": "p2", "face_similarity": 0.70, "age": 40, "gender": "female", "lat": 28.61, "lng": 77.20},
            {"person_id": "p3", "face_similarity": 0.55, "age": 30, "gender": "male", "lat": 19.20, "lng": 72.90},
        ],
        "input_metadata": {"age": 26, "gender": "male", "lat": 19.08, "lng": 72.88},
    }

    resp = flask_client.post("/process", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()

    # Only p1 should be a match; p2/p3 are NO_MATCH
    assert data["top_matches"] == [
        {"person_id": "p1", "score": pytest.approx(0.93, abs=1e-4), "label": "STRONG_MATCH", "status": "confirmed"}
    ]

    assert data["summary"] == {"strong": 1, "possible": 0, "rejected": 2}

    # DB actions: only STRONG_MATCH and POSSIBLE_MATCH are stored; here only p1 qualifies
    assert len(stored) == 1
    assert stored[0]["person_id"] == "p1"
    assert stored[0]["sighting_id"] == "S-1"
    assert stored[0]["status"] == "confirmed"


def test_missing_sighting_id_is_rejected(flask_client) -> None:
    resp = flask_client.post(
        "/process",
        json={"candidates": [], "input_metadata": {}},
    )
    assert resp.status_code == 400
    body = resp.get_json()
    assert body["error"]["code"] == "MISSING_SIGHTING_ID"


def test_edge_cases_missing_metadata_do_not_crash() -> None:
    # Missing age/gender/location on candidate and input
    breakdown = score_candidate(
        {"person_id": "p1", "face_similarity": 0.9},
        {},
    )
    assert breakdown.age_score == 0.0
    assert breakdown.gender_score == 0.0
    assert breakdown.proximity_score == 0.0
    assert breakdown.final_score == pytest.approx(0.63, abs=1e-4)


def test_alert_logging(monkeypatch, caplog, flask_client) -> None:
    # Mock persistence
    monkeypatch.setattr(
        "src.pipeline_c.case_service.CaseMatchService.create_case_matches",
        lambda self, records: [],
    )

    caplog.set_level(logging.DEBUG)

    payload = {
        "sighting_id": "S-2",
        "candidates": [
            {"person_id": "p1", "face_similarity": 0.90, "age": 25, "gender": "male", "lat": 19.07, "lng": 72.87},
            {"person_id": "p2", "face_similarity": 0.70, "age": 40, "gender": "female", "lat": 28.61, "lng": 77.20},
        ],
        "input_metadata": {"age": 26, "gender": "male", "lat": 19.08, "lng": 72.88},
    }

    resp = flask_client.post("/process", json=payload)
    assert resp.status_code == 200

    # Strong match triggers 🚨 log
    assert any("🚨 ALERT: Strong match found" in rec.message for rec in caplog.records)


def test_invalid_candidates_type_is_rejected(flask_client) -> None:
    resp = flask_client.post(
        "/process",
        json={"sighting_id": "S-3", "candidates": "not-a-list", "input_metadata": {}},
    )
    assert resp.status_code == 400
    body = resp.get_json()
    assert body["error"]["code"] == "INVALID_CANDIDATES"


def test_invalid_input_metadata_type_is_rejected(flask_client) -> None:
    resp = flask_client.post(
        "/process",
        json={"sighting_id": "S-4", "candidates": [], "input_metadata": []},
    )
    assert resp.status_code == 400
    body = resp.get_json()
    assert body["error"]["code"] == "INVALID_INPUT_METADATA"


def test_top_matches_are_limited_to_3_and_exclude_no_match(monkeypatch, flask_client) -> None:
    monkeypatch.setattr(
        "src.pipeline_c.case_service.CaseMatchService.create_case_matches",
        lambda self, records: ["fake-id" for _ in records],
    )

    payload = {
        "sighting_id": "S-5",
        "candidates": [
            {"person_id": "p1", "face_similarity": 0.95, "age": 30, "gender": "male", "lat": 19.08, "lng": 72.88},
            {"person_id": "p2", "face_similarity": 0.92, "age": 30, "gender": "male", "lat": 19.08, "lng": 72.88},
            {"person_id": "p3", "face_similarity": 0.89, "age": 30, "gender": "male", "lat": 19.08, "lng": 72.88},
            {"person_id": "p4", "face_similarity": 0.86, "age": 30, "gender": "male", "lat": 19.08, "lng": 72.88},
            {"person_id": "p5", "face_similarity": 0.40, "age": 50, "gender": "female", "lat": 0.0, "lng": 0.0},
        ],
        "input_metadata": {"age": 30, "gender": "male", "lat": 19.08, "lng": 72.88},
    }

    resp = flask_client.post("/process", json=payload)
    assert resp.status_code == 200
    body = resp.get_json()

    assert len(body["top_matches"]) == 3
    assert [item["person_id"] for item in body["top_matches"]] == ["p1", "p2", "p3"]
    assert all(item["label"] != "NO_MATCH" for item in body["top_matches"])
    assert body["summary"] == {"strong": 4, "possible": 0, "rejected": 1}
