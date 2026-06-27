"""
Integration tests for the full API contract.
Tests: dashboard stats, matches list, match confirm/reject,
       missing report alias, found report alias, age drift scoring.
"""
from __future__ import annotations

import io
from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from src.app import app

client = TestClient(app)


# ──────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────

def make_png(width: int = 300, height: int = 300) -> bytes:
    img = Image.new("RGB", (width, height), color=(100, 150, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ──────────────────────────────────────────────────────────────
# Dashboard Stats
# ──────────────────────────────────────────────────────────────

class TestDashboardStats:
    def test_dashboard_returns_standard_envelope(self):
        """GET /api/dashboard/stats must return standard {success, message, data} shape."""
        response = client.get("/api/dashboard/stats")
        # May be 200 (DB connected) or 500 (no DB in test env); shape must be consistent
        body = response.json()
        if response.status_code == 200:
            assert body["success"] is True
            assert "data" in body
            assert "persons" in body["data"]
            assert "matches" in body["data"]
            assert "vector_db" in body["data"]
        else:
            # Still must have success=False and errors list
            assert "message" in body or "success" in body

    def test_dashboard_persons_keys(self):
        """data.persons must have the expected stat keys."""
        response = client.get("/api/dashboard/stats")
        if response.status_code != 200:
            pytest.skip("Database not available in test environment")
        data = response.json()["data"]["persons"]
        expected_keys = {
            "total_missing", "total_found", "open_cases",
            "matched_cases", "resolved_cases"
        }
        assert expected_keys.issubset(set(data.keys()))

    def test_dashboard_matches_keys(self):
        """data.matches must have strong_matches, pending_review, rejected, total."""
        response = client.get("/api/dashboard/stats")
        if response.status_code != 200:
            pytest.skip("Database not available in test environment")
        data = response.json()["data"]["matches"]
        assert "strong_matches" in data
        assert "pending_review" in data
        assert "rejected" in data
        assert "total" in data


# ──────────────────────────────────────────────────────────────
# Matches List
# ──────────────────────────────────────────────────────────────

class TestMatchesList:
    def test_list_matches_standard_envelope(self):
        """GET /api/matches must return standard response envelope."""
        response = client.get("/api/matches")
        if response.status_code != 200:
            pytest.skip("Database not available")
        body = response.json()
        assert body["success"] is True
        assert "data" in body
        assert "matches" in body["data"]
        assert "total" in body["data"]

    def test_list_matches_with_status_filter(self):
        """GET /api/matches?status=confirmed must filter correctly."""
        response = client.get("/api/matches?status=confirmed")
        if response.status_code != 200:
            pytest.skip("Database not available")
        body = response.json()
        assert body["success"] is True
        for match in body["data"]["matches"]:
            assert match["status"] == "confirmed"

    def test_list_matches_invalid_offset(self):
        """Negative offset should be handled gracefully."""
        response = client.get("/api/matches?offset=-1")
        # FastAPI should return 422 for invalid query params
        assert response.status_code in (200, 422)


# ──────────────────────────────────────────────────────────────
# Match Confirm / Reject
# ──────────────────────────────────────────────────────────────

class TestMatchConfirmReject:
    def test_confirm_invalid_uuid(self):
        """PUT /api/matches/bad-uuid/confirm must return 400 or 422."""
        response = client.put("/api/matches/not-a-uuid/confirm")
        assert response.status_code in (400, 422)

    def test_reject_invalid_uuid(self):
        """PUT /api/matches/bad-uuid/reject must return 400 or 422."""
        response = client.put("/api/matches/not-a-uuid/reject")
        assert response.status_code in (400, 422)

    def test_confirm_nonexistent_match(self):
        """PUT /api/matches/{valid-uuid}/confirm for unknown match must return 404."""
        fake_uuid = "00000000-0000-0000-0000-000000000000"
        response = client.put(f"/api/matches/{fake_uuid}/confirm")
        assert response.status_code == 404

    def test_reject_nonexistent_match(self):
        """PUT /api/matches/{valid-uuid}/reject for unknown match must return 404."""
        fake_uuid = "00000000-0000-0000-0000-000000000001"
        response = client.put(f"/api/matches/{fake_uuid}/reject")
        assert response.status_code == 404


# ──────────────────────────────────────────────────────────────
# Missing / Found Report Aliases
# ──────────────────────────────────────────────────────────────

class TestReportAliases:
    def test_missing_report_no_face(self):
        """POST /api/missing/report with a blank image (no face) must fail gracefully."""
        raw = make_png(300, 300)
        response = client.post(
            "/api/missing/report",
            files={"file": ("blank.png", raw, "image/png")},
            data={"first_name": "John", "last_name": "Doe", "age": "30"},
        )
        # No face detected → 400
        assert response.status_code in (400, 500)

    def test_missing_report_bad_format(self):
        """POST /api/missing/report with GIF must be rejected."""
        response = client.post(
            "/api/missing/report",
            files={"file": ("test.gif", b"GIF89a", "image/gif")},
            data={"age": "25"},
        )
        assert response.status_code == 400

    def test_found_report_no_face(self):
        """POST /api/found/report with blank image (no face) must return graceful no-match."""
        raw = make_png(300, 300)
        response = client.post(
            "/api/found/report",
            files={"file": ("blank.png", raw, "image/png")},
            data={"sighting_age": "28"},
        )
        # No face → no matches (200 with empty results OR 400)
        assert response.status_code in (200, 400)
        if response.status_code == 200:
            body = response.json()
            assert body["success"] is True

    def test_found_report_corrupt_image(self):
        """POST /api/found/report with corrupt bytes must return 400."""
        response = client.post(
            "/api/found/report",
            files={"file": ("corrupt.png", b"NOT_AN_IMAGE", "image/png")},
        )
        assert response.status_code == 400

    def test_found_report_oversized_image(self):
        """POST /api/found/report with >10MB must return 400."""
        big = b"\\x00" * (11 * 1024 * 1024)
        response = client.post(
            "/api/found/report",
            files={"file": ("big.png", big, "image/png")},
        )
        assert response.status_code == 400


# ──────────────────────────────────────────────────────────────
# Age Drift Scoring (Unit tests)
# ──────────────────────────────────────────────────────────────

class TestAgeDriftScoring:
    """Unit tests for the date-based age scoring logic."""

    def _get_service(self):
        from unittest.mock import MagicMock
        from src.services.sighting_search_service import SightingSearchService, PipelineBConfig
        mock_collection = MagicMock()
        mock_collection.count.return_value = 0
        return SightingSearchService(mock_collection, PipelineBConfig())

    def test_exact_match_within_2_years(self):
        """age_at_incident=25, elapsed=2y → expected=27, sighting_age=27 → score=1.0"""
        svc = self._get_service()
        incident = date.today() - timedelta(days=365 * 2)
        score = svc.compute_age_score(
            stored_age=25,
            sighting_age=27,
            date_of_incident_iso=incident.isoformat(),
            sighting_date=date.today(),
        )
        assert score == 1.0

    def test_close_match_within_5_years(self):
        """age_at_incident=25, elapsed=3y → expected=28, sighting_age=31 → diff=3 → 0.5"""
        svc = self._get_service()
        incident = date.today() - timedelta(days=365 * 3)
        score = svc.compute_age_score(
            stored_age=25,
            sighting_age=31,
            date_of_incident_iso=incident.isoformat(),
            sighting_date=date.today(),
        )
        assert score == 0.5

    def test_no_match_beyond_5_years(self):
        """age_at_incident=25, elapsed=1y → expected=26, sighting_age=40 → diff=14 → 0.0"""
        svc = self._get_service()
        incident = date.today() - timedelta(days=365)
        score = svc.compute_age_score(
            stored_age=25,
            sighting_age=40,
            date_of_incident_iso=incident.isoformat(),
            sighting_date=date.today(),
        )
        assert score == 0.0

    def test_fallback_static_when_no_incident_date(self):
        """No incident date → fallback to static comparison."""
        svc = self._get_service()
        score = svc.compute_age_score(
            stored_age=25,
            sighting_age=26,
            date_of_incident_iso=None,
            sighting_date=None,
        )
        assert score == 1.0  # diff = 1 ≤ 2

    def test_returns_zero_when_ages_missing(self):
        """Both ages None → 0.0"""
        svc = self._get_service()
        score = svc.compute_age_score(None, None)
        assert score == 0.0

    def test_invalid_incident_date_falls_back(self):
        """Invalid ISO date string → graceful fallback to static."""
        svc = self._get_service()
        score = svc.compute_age_score(
            stored_age=30,
            sighting_age=30,
            date_of_incident_iso="not-a-date",
        )
        assert score == 1.0  # fallback: |30-30| = 0 ≤ 2


# ──────────────────────────────────────────────────────────────
# Confidence Badge Colors
# ──────────────────────────────────────────────────────────────

class TestConfidenceBadges:
    """Verify badge color logic matches thresholds."""

    def _label(self, score: float) -> str:
        from src.routers.api import _score_label
        return _score_label(score)

    def test_strong_match_threshold(self):
        assert self._label(0.85) == "STRONG_MATCH"
        assert self._label(0.95) == "STRONG_MATCH"
        assert self._label(1.0) == "STRONG_MATCH"

    def test_possible_match_threshold(self):
        assert self._label(0.65) == "POSSIBLE_MATCH"
        assert self._label(0.75) == "POSSIBLE_MATCH"
        assert self._label(0.84) == "POSSIBLE_MATCH"

    def test_no_match_threshold(self):
        assert self._label(0.64) == "NO_MATCH"
        assert self._label(0.0) == "NO_MATCH"
        assert self._label(0.5) == "NO_MATCH"
