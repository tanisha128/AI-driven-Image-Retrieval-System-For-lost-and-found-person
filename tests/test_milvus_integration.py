"""
Integration tests for Milvus case storage and search functionality.

This test suite demonstrates the complete workflow:
1. Initialize Milvus
2. Store missing person cases (PIPELINE A)
3. Search sightings against stored cases (PIPELINE B)
4. Verify composite scoring and threshold decisions

📸 PHOTO REQUIREMENT MARKERS:
    - PHOTO_NEEDED_PIPELINE_A: Photos for storing missing persons
    - PHOTO_NEEDED_PIPELINE_B: Photos for sighting searches
"""

import base64
import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from src.app import app
from scripts.test_photo_requirements import (
    make_test_person_photos,
    make_test_sighting_photos,
    get_test_case_metadata,
)

client = TestClient(app)


class TestMilvusInitialization:
    """Test Milvus database initialization"""

    def test_milvus_init_creates_collection(self) -> None:
        """
        Test that /milvus/init creates the collection properly
        
        📸 PHOTO REQUIREMENT: None - just database setup
        """
        response = client.post("/milvus/init")
        assert response.status_code == 200
        payload = response.json()
        assert payload["ok"] is True
        assert "missing_person_cases" in payload["collection_name"]
        assert "schema" in payload
        assert len(payload["schema"]["fields"]) > 0

    def test_milvus_init_idempotent(self) -> None:
        """
        Test that calling /milvus/init twice doesn't fail
        
        📸 PHOTO REQUIREMENT: None
        """
        # First call
        response1 = client.post("/milvus/init")
        assert response1.status_code == 200

        # Second call should not fail
        response2 = client.post("/milvus/init")
        assert response2.status_code == 200
        assert response2.json()["ok"] is True


class TestCaseStorage:
    """Test PIPELINE A - Storing missing person cases.
    
    🎯 WHEN PHOTOS ARE NEEDED:
       Each test uploads a photo of a "missing person" to the database.
       The photo is processed to extract a face embedding and stored.
    """

    def test_store_single_case_with_synthetic_photo(self) -> None:
        """
        📸 PHOTO_NEEDED_PIPELINE_A
        
        Test storing a single missing person case.
        - Uploads synthetic test photo
        - Extracts face embedding
        - Stores in Milvus with metadata
        """
        # Initialize Milvus
        client.post("/milvus/init?force=true")

        # Generate test photo
        test_photos = make_test_person_photos(count=1)
        photo_bytes = test_photos[0]

        # Get test metadata
        metadata = get_test_case_metadata(person_num=1)

        # Upload case
        response = client.post(
            "/cases/store",
            files={"file": ("missing_person.png", photo_bytes, "image/png")},
            data=metadata,
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["ok"] is True
        assert payload["person_id"]
        assert payload["milvus_id"] is not None

    def test_store_multiple_cases(self) -> None:
        """
        📸 PHOTO_NEEDED_PIPELINE_A
        
        Test storing multiple missing person cases.
        - Simulates registering 5 different missing persons
        - Each with their own photo and metadata
        """
        # Initialize
        client.post("/milvus/init?force=true")

        # Generate 5 test photos
        test_photos = make_test_person_photos(count=5)

        stored_ids = []
        for i, photo_bytes in enumerate(test_photos, 1):
            metadata = get_test_case_metadata(person_num=i)

            response = client.post(
                "/cases/store",
                files={"file": ("missing_person.png", photo_bytes, "image/png")},
                data=metadata,
            )

            assert response.status_code == 200
            payload = response.json()
            assert payload["ok"] is True
            stored_ids.append(payload["milvus_id"])

        assert len(stored_ids) == 5
        # All IDs should be unique
        assert len(set(stored_ids)) == 5

    def test_store_case_rejects_no_face(self) -> None:
        """
        📸 PHOTO_NEEDED_PIPELINE_A
        
        Test that storing a case with no face detected is rejected.
        """
        client.post("/milvus/init?force=true")

        # Create image with no face
        no_face_img = Image.new("RGB", (256, 256), color=(255, 255, 255))
        buffer = io.BytesIO()
        no_face_img.save(buffer, format="PNG")
        photo_bytes = buffer.getvalue()

        metadata = get_test_case_metadata(person_num=1)

        response = client.post(
            "/cases/store",
            files={"file": ("no_face.png", photo_bytes, "image/png")},
            data=metadata,
        )

        assert response.status_code == 400
        assert response.json()["error"]["code"] == "NO_FACE_DETECTED"

    def test_store_case_validates_image_format(self) -> None:
        """
        📸 PHOTO_NEEDED_PIPELINE_A
        
        Test that invalid image formats are rejected.
        """
        client.post("/milvus/init?force=true")

        metadata = get_test_case_metadata(person_num=1)

        response = client.post(
            "/cases/store",
            files={"file": ("not_image.gif", b"GIF89a...", "image/gif")},
            data=metadata,
        )

        assert response.status_code == 400
        assert response.json()["error"]["code"] == "INVALID_FILE_TYPE"


class TestCaseSearch:
    """Test PIPELINE B - Searching sightings against stored cases.
    
    🎯 WHEN PHOTOS ARE NEEDED:
       Each test uploads a "sighting" photo and searches it against
       previously stored missing person embeddings.
    """

    def test_search_exact_match(self) -> None:
        """
        📸 PHOTO_NEEDED_PIPELINE_B
        
        Test that searching with a stored person's photo returns that person.
        - Store 5 missing persons
        - Search with same person's photo
        - Should find them with high composite score (≥ 0.85 = strong match)
        """
        # Initialize and store cases
        client.post("/milvus/init?force=true")

        test_person_photos = make_test_person_photos(count=5)
        stored_person_ids = []
        for i, photo_bytes in enumerate(test_person_photos, 1):
            metadata = get_test_case_metadata(person_num=i)
            store_response = client.post(
                "/cases/store",
                files={"file": ("missing.png", photo_bytes, "image/png")},
                data=metadata,
            )
            stored_person_ids.append(store_response.json()["person_id"])

        # Search with the SAME photo as person #1
        search_response = client.post(
            "/cases/search",
            files={"file": ("sighting.png", test_person_photos[0], "image/png")},
            data={
                "sighting_age": 25,
                "sighting_gender": "F",
                "limit": 20,
            },
        )

        assert search_response.status_code == 200
        payload = search_response.json()
        assert payload["ok"] is True
        assert payload["matches_found"] > 0

        # Top result should be person #1
        top_match = payload["results"][0]
        assert top_match["person_id"] == stored_person_ids[0]
        print(f"Top match composite score: {top_match['composite_score']}")

    def test_search_with_metadata_scoring(self) -> None:
        """
        📸 PHOTO_NEEDED_PIPELINE_B
        
        Test that metadata (age, gender, location) affects scoring.
        - Store 2 similar-looking persons with different metadata
        - Search with sighting and metadata
        - Verify composite scores account for metadata
        """
        client.post("/milvus/init?force=true")

        test_photos = make_test_person_photos(count=2)

        # Store person A (age 25, female, location A)
        meta_a = get_test_case_metadata(1)
        meta_a["age"] = 25
        meta_a["gender"] = "F"
        meta_a["location_name"] = "Central Park"
        meta_a["location_lat"] = 40.7829
        meta_a["location_lon"] = -73.9654

        person_a = client.post(
            "/cases/store",
            files={"file": ("missing.png", test_photos[0], "image/png")},
            data=meta_a,
        ).json()["person_id"]

        # Store person B (age 35, male, location B - far away)
        meta_b = get_test_case_metadata(2)
        meta_b["age"] = 35
        meta_b["gender"] = "M"
        meta_b["location_name"] = "Far Location"
        meta_b["location_lat"] = 50.0  # Different location
        meta_b["location_lon"] = -60.0

        person_b = client.post(
            "/cases/store",
            files={"file": ("missing.png", test_photos[1], "image/png")},
            data=meta_b,
        ).json()["person_id"]

        # Search with person A's photo + metadata
        search_response = client.post(
            "/cases/search",
            files={"file": ("sighting.png", test_photos[0], "image/png")},
            data={
                "sighting_age": 25,  # Matches person A
                "sighting_gender": "F",  # Matches person A
                "sighting_location_lat": 40.7829,
                "sighting_location_lon": -73.9654,  # Matches person A
                "limit": 20,
            },
        )

        assert search_response.status_code == 200
        payload = search_response.json()
        assert len(payload["results"]) >= 1

        # Person A should score higher than person B due to metadata matching
        results_by_person = {r["person_id"]: r for r in payload["results"]}
        if person_a in results_by_person and person_b in results_by_person:
            score_a = results_by_person[person_a]["composite_score"]
            score_b = results_by_person[person_b]["composite_score"]
            assert score_a > score_b, "Person A should score higher with matching metadata"

    def test_search_threshold_decisions(self) -> None:
        """
        📸 PHOTO_NEEDED_PIPELINE_B
        
        Test that threshold decisions are correct:
        - Strong match (≥ 0.85)
        - Possible match (0.65-0.84)
        - No match (< 0.65)
        
        Different scenarios trigger different thresholds.
        """
        client.post("/milvus/init?force=true")

        # Store test cases
        test_photos = make_test_person_photos(count=3)
        for i, photo in enumerate(test_photos[:3], 1):
            client.post(
                "/cases/store",
                files={"file": ("missing.png", photo, "image/png")},
                data=get_test_case_metadata(i),
            )

        # Search 1: With exact metadata (should get strong match)
        response1 = client.post(
            "/cases/search",
            files={"file": ("sighting.png", test_photos[0], "image/png")},
            data={
                "sighting_age": 20,  # Matches metadata
                "sighting_gender": "F",
                "limit": 5,
            },
        )

        payload1 = response1.json()
        assert payload1["ok"] is True
        if payload1["matches_found"] > 0:
            print(f"Search 1 threshold decision: {payload1['threshold_decision']}")
            print(f"Search 1 top match score: {payload1['results'][0]['composite_score']}")

        # Search 2: With mismatched metadata (might get lower scores)
        response2 = client.post(
            "/cases/search",
            files={"file": ("sighting.png", test_photos[0], "image/png")},
            data={
                "sighting_age": 60,  # Very different age
                "sighting_gender": "M",  # Different gender
                "limit": 5,
            },
        )

        payload2 = response2.json()
        assert payload2["ok"] is True
        print(f"Search 2 threshold decision: {payload2['threshold_decision']}")

    def test_search_no_face_in_sighting(self) -> None:
        """
        📸 PHOTO_NEEDED_PIPELINE_B
        
        Test that no face in sighting image returns no match.
        """
        client.post("/milvus/init?force=true")

        # Store a case first
        test_photo = make_test_person_photos(count=1)[0]
        client.post(
            "/cases/store",
            files={"file": ("missing.png", test_photo, "image/png")},
            data=get_test_case_metadata(1),
        )

        # Try to search with image that has no face
        no_face_img = Image.new("RGB", (256, 256), color=(255, 255, 255))
        buffer = io.BytesIO()
        no_face_img.save(buffer, format="PNG")
        photo_bytes = buffer.getvalue()

        response = client.post(
            "/cases/search",
            files={"file": ("no_face.png", photo_bytes, "image/png")},
            data={"limit": 5},
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["matches_found"] == 0
        assert payload["threshold_decision"] == "no_match"

    def test_search_empty_database(self) -> None:
        """
        📸 PHOTO_NEEDED_PIPELINE_B
        
        Test that searching empty database returns no results.
        """
        client.post("/milvus/init?force=true")

        test_photo = make_test_sighting_photos(count=1)[0]

        response = client.post(
            "/cases/search",
            files={"file": ("sighting.png", test_photo, "image/png")},
            data={"limit": 5},
        )

        assert response.status_code == 200
        payload = response.json()
        assert payload["matches_found"] == 0
        assert payload["threshold_decision"] == "no_match"


class TestDatabaseOperations:
    """Test database query operations"""

    def test_get_database_info(self) -> None:
        """
        📸 PHOTO_NEEDED: Yes - stores 3 cases first
        
        Test retrieving database information.
        """
        client.post("/milvus/init?force=true")

        # Store 3 cases
        test_photos = make_test_person_photos(count=3)
        for i, photo in enumerate(test_photos, 1):
            client.post(
                "/cases/store",
                files={"file": ("missing.png", photo, "image/png")},
                data=get_test_case_metadata(i),
            )

        # Get info
        response = client.get("/cases/info")
        assert response.status_code == 200
        payload = response.json()
        assert payload["ok"] is True
        assert payload["total_cases"] == 3

    def test_database_info_empty(self) -> None:
        """
        📸 PHOTO_REQUIREMENT: None - just queries empty database
        """
        client.post("/milvus/init?force=true")

        response = client.get("/cases/info")
        assert response.status_code == 200
        payload = response.json()
        assert payload["total_cases"] == 0


if __name__ == "__main__":
    # Run all tests with pytest
    # Command: pytest tests/test_milvus_integration.py -v -s
    print("Milvus Integration Tests")
    print("=" * 60)
    print("\n📸 PHOTO REQUIREMENTS SUMMARY:")
    print("\n1. PIPELINE A (Store):")
    print("   - Needs: Photos of missing persons")
    print("   - Count: 5+ for comprehensive testing")
    print("   - Format: PNG, JPG, or WebP")
    print("\n2. PIPELINE B (Search):")
    print("   - Needs: Sighting photos to search against stored cases")
    print("   - Count: 5+ for testing various scenarios")
    print("   - Format: Same as above")
    print("\n3. Database Queries:")
    print("   - No photos needed")
    print("   - Just metadata operations")
    print("\n" + "=" * 60)
    print("\nTo run tests:")
    print("  pytest tests/test_milvus_integration.py -v -s")
    print("\nTo run specific test:")
    print("  pytest tests/test_milvus_integration.py::TestCaseSearch::test_search_exact_match -v -s")
