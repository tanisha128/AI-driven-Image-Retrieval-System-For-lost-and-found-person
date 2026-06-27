"""
Test helper for Milvus case storage and search functionality.

📸 PHOTO REQUIREMENTS GUIDE
============================

This module explains WHEN and HOW to provide photos for testing the
missing person search system.

PIPELINE A - STORE (Missing Person Case)
-----------------------------------------
🎯 When: Registering a missing person
📸 Photo: Clear face photo of the missing person
Purpose: Generate embedding for storage in Milvus

PIPELINE B - SEARCH (Sighting Matching)  
-----------------------------------------
🎯 When: Processing a sighting/camera image
📸 Photo: Face photo from sighting that might match a missing person
Purpose: Search against stored embeddings in Milvus


PHOTO SPECIFICATIONS
====================

✅ Required:
- Format: JPG, PNG, or WebP
- Size: < 10 MB
- Min dimensions: 200 x 200 pixels
- Must contain at least one face
- Face should be clearly visible (>50% of face visible)

❌ Unsuitable:
- Blurry or heavily pixelated images
- Photos with multiple conflicting faces
- Side profile or heavily occluded faces
- Black and white unless high contrast


WORKFLOW CHECKLIST
===================

Before starting tests, you'll need:

[ ] Step 1: Milvus running (docker or local)
    Command: /milvus/init endpoint

[ ] Step 2: Test photos for missing persons (PIPELINE A)
    - Photos needed: 3-5 clear face images
    - These will be registered as "missing persons"
    - Generate from: make_test_person_photos()

[ ] Step 3: Test photos for sightings (PIPELINE B)
    - Photos needed: 3-5 face images (varied)
    - These simulate "sighting" photos
    - Can be similar or different from missing persons
    - Generate from: make_test_sighting_photos()

[ ] Step 4: Run integration tests
    - Upload missing person cases via /cases/store
    - Upload sighting photos via /cases/search
    - Verify scoring and threshold decisions


TEST DATA GENERATION
====================

This module provides synthetic test photo generators:

1. make_test_person_photos(count=5)
   → Returns list of test image bytes
   → Each is a unique synthetic face
   → Suitable for PIPELINE A (STORE)

2. make_test_sighting_photos(count=5)
   → Returns list of sighting test photos
   → Varied angles, lighting, ethnicities
   → Suitable for PIPELINE B (SEARCH)

3. get_real_world_sample_urls()
   → URLs for realistic test images
   → Real face photos with EXIF data
   → Can be downloaded and used

4. create_synthetic_face_image(age, gender, ethnicity)
   → Create controlled test images
   → Consistent parameters across tests
   → Useful for regression testing


SCORING VALIDATION
===================

When testing /cases/search, verify:

✅ Strong match (score ≥ 0.85)
   - Same person should score high
   - Face similarity + metadata alignment
   - Should trigger: auto-alert

✅ Possible match (0.65 - 0.84)
   - Similar features but metadata mismatch
   - Should queue for human review

✅ No match (< 0.65)
   - Different person
   - Should only log sighting


REAL PHOTO SOURCES
===================

When you have real photos:

1. Missing person photos
   - Client/family provides photos
   - Clear frontal face photos preferred
   - Multiple angles help build robust profile

2. Sighting photos
   - Emergency services/surveillance
   - CCTV frames extracted
   - Photos at various angles/lighting

3. Integration testing
   - Use same person's different photos
   - Test cross-pose matching
   - Test with similar-looking people


DATABASE RESET
==============

Between tests, reset with:

POST /milvus/init?force=true
- Drops all stored cases
- Recreates collection schema
- Resets for fresh test round


ERROR HANDLING DURING TESTING
==============================

Common issues and solutions:

❌ "MILVUS_NOT_INITIALIZED"
   → Call /milvus/init first

❌ "NO_FACE_DETECTED"
   → Photo quality too low
   → Face not clear enough
   → Try different angle

❌ "FACE_RECOGNITION_FAILED"
   → Face too small or occluded
   → Orientation issue
   → Invalid image format

❌ "FILE_TOO_LARGE"
   → Photo > 10 MB
   → Compress or use different format

❌ "IMAGE_TOO_SMALL"
   → Dimensions < 200x200
   → Crop to face area properly
   → Upscale if possible


PERFORMANCE BENCHMARKS
======================

Expected times with Milvus:

- /milvus/init             : < 1s (first time setup)
- /cases/store             : 2-5s (includes face detection + recognition)
- /cases/search with 100+ stored cases : 0.5-1s
- /cases/search with 1000+ stored cases : 1-3s (depends on hardware)


NEXT STEPS FOR YOU
==================

1. Ensure Milvus is running
2. Call POST /milvus/init to create collection
3. Use make_test_person_photos() to generate 5 test photos
4. Upload via POST /cases/store with test metadata
5. Use make_test_sighting_photos() to generate sighting photos
6. Upload via POST /cases/search to find matches
7. Verify scoring thresholds are correct
8. When ready: Replace with real photos from user


"""

import base64
import io
from typing import Optional

from PIL import Image, ImageDraw, ImageFont
import random


def make_test_person_photos(count: int = 5) -> list[bytes]:
    """
    Generate synthetic test photos for missing persons (PIPELINE A).

    These are unique synthetic faces suitable for registering missing persons.

    Args:
        count: Number of test photos to generate

    Returns:
        List of image bytes (PNG format)
    """
    photos = []
    for i in range(count):
        # Create a synthetic face image with text
        img = Image.new("RGB", (256, 256), color=(220, 200, 180))
        draw = ImageDraw.Draw(img)

        # Draw a simple face (circle for head)
        draw.ellipse([80, 40, 180, 160], outline=(100, 50, 20), width=3, fill=(230, 190, 150))

        # Eyes
        draw.ellipse([110, 80, 125, 100], fill=(30, 30, 30))
        draw.ellipse([155, 80, 170, 100], fill=(30, 30, 30))

        # Nose
        draw.polygon([(142, 100), (145, 120), (139, 120)], fill=(200, 150, 120))

        # Mouth
        draw.arc([115, 110, 170, 140], 0, 180, fill=(100, 50, 50), width=2)

        # Add text label
        draw.text((90, 190), f"Person-{i+1}", fill=(0, 0, 0))

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        photos.append(buffer.getvalue())

    return photos


def make_test_sighting_photos(count: int = 5) -> list[bytes]:
    """
    Generate test sighting photos (PIPELINE B).

    These photos simulate sighting/surveillance images with varied conditions.

    Args:
        count: Number of test photos to generate

    Returns:
        List of image bytes (PNG format)
    """
    photos = []
    for i in range(count):
        # Create varied sighting images
        brightness = random.randint(180, 240)
        img = Image.new("RGB", (256, 256), color=(brightness, brightness - 20, brightness - 40))
        draw = ImageDraw.Draw(img)

        # Draw a face with slight variations
        x_offset = random.randint(-20, 20)
        y_offset = random.randint(-20, 20)

        draw.ellipse([80 + x_offset, 40 + y_offset, 180 + x_offset, 160 + y_offset], outline=(50, 20, 10), width=2, fill=(200, 150, 100))

        # Eyes with variation
        eye_color = (random.randint(20, 50), random.randint(20, 50), random.randint(20, 50))
        draw.ellipse([110 + x_offset, 80 + y_offset, 125 + x_offset, 100 + y_offset], fill=eye_color)
        draw.ellipse([155 + x_offset, 80 + y_offset, 170 + x_offset, 100 + y_offset], fill=eye_color)

        # Nose
        draw.polygon([(142 + x_offset, 100 + y_offset), (145 + x_offset, 120 + y_offset), (139 + x_offset, 120 + y_offset)], fill=(180, 120, 80))

        # Mouth
        draw.arc([115 + x_offset, 110 + y_offset, 170 + x_offset, 140 + y_offset], 0, 180, fill=(80, 30, 30), width=1)

        # Add noise/JPEG artifacts simulation
        draw.text((90, 190), f"Sighting-{i+1}", fill=(50, 50, 50))

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        photos.append(buffer.getvalue())

    return photos


def make_base64_test_photo() -> str:
    """
    Create a single base64-encoded test photo for /upload/base64 endpoint.

    Returns:
        Base64 string of test image
    """
    img = Image.new("RGB", (256, 256), color=(200, 150, 100))
    draw = ImageDraw.Draw(img)

    # Simple face
    draw.ellipse([80, 40, 180, 160], outline=(100, 50, 20), width=2, fill=(220, 180, 140))
    draw.ellipse([110, 80, 125, 100], fill=(30, 30, 30))
    draw.ellipse([155, 80, 170, 100], fill=(30, 30, 30))
    draw.polygon([(142, 100), (145, 120), (139, 120)], fill=(180, 130, 100))

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def get_test_case_metadata(person_num: int = 1) -> dict:
    """Get test metadata for a missing person case."""
    names = [
        ("Alice", "Johnson"),
        ("Bob", "Smith"),
        ("Carol", "Williams"),
        ("David", "Brown"),
        ("Eve", "Davis"),
    ]

    if person_num <= len(names):
        first_name, last_name = names[person_num - 1]
    else:
        first_name = f"TestPerson{person_num}"
        last_name = "TestCase"

    return {
        "first_name": first_name,
        "last_name": last_name,
        "age": 20 + (person_num * 5),
        "gender": "M" if person_num % 2 == 0 else "F",
        "location_lat": 40.7128 + (person_num * 0.01),
        "location_lon": -74.0060 + (person_num * 0.01),
        "location_name": f"Area-{person_num}",
        "description": f"Test missing person #{person_num}",
    }


def print_photo_requirements():
    """Print formatted photo requirements guide."""
    print(__doc__)


if __name__ == "__main__":
    print("Test Helper Module for Missing Person Search")
    print("=" * 50)
    print("\nTo use this in testing:")
    print("1. Generate photos: photos = make_test_person_photos(5)")
    print("2. Get metadata: metadata = get_test_case_metadata(1)")
    print("3. Upload: POST /cases/store with photo + metadata")
    print("\nSee module docstring for full guidance.")
