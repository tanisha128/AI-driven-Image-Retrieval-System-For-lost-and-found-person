"""
Example: Pipeline B (SEARCH/SIGHTING) Usage

This demonstrates how to use the sighting search service with sample data.
"""

import asyncio
from uuid import uuid4

# Example 1: Direct service usage
def example_service_usage():
    """Example of using SightingSearchService directly"""
    from src.services.sighting_search_service import SightingSearchService, PipelineBConfig
    from src.services.milvus_service import MilvusService
    import numpy as np
    
    # Initialize Milvus
    milvus = MilvusService()
    if not milvus.collection_exists():
        milvus.create_collection()
    
    collection = milvus.get_collection()
    
    # Initialize Pipeline B search service with custom config
    config = PipelineBConfig(
        limit=20,
        ef=64,
        face_similarity_threshold=0.50,
        strong_match_threshold=0.85,
        possible_match_threshold=0.65,
    )
    
    search_service = SightingSearchService(collection, config)
    
    # Sample normalized embedding (L2-normalized, 128-dim)
    sighting_embedding = np.random.randn(128).astype(np.float32)
    sighting_embedding = sighting_embedding / np.linalg.norm(sighting_embedding)
    
    # Sighting metadata
    sighting_metadata = {
        "age": 28,
        "gender": "male",
        "latitude": 40.7128,  # NYC
        "longitude": -74.0060,
    }
    
    # Execute Pipeline B search
    results = search_service.pipeline_b_search(
        embedding=sighting_embedding.tolist(),
        sighting_metadata=sighting_metadata,
        top_n=3,
    )
    
    print("Pipeline B Search Results:")
    print(f"  Total candidates: {results['total_candidates']}")
    print(f"  Threshold decision: {results['threshold_decision']}")
    print(f"  Top matches:")
    for match in results["top_matches"]:
        print(f"    - {match['person_id']}: {match['label']} (score={match['score']})")
    
    return results


# Example 2: API Request Format
def example_api_request():
    """Example of API request/response format"""
    
    # POST request to /cases/search with form data:
    request_example = """
    POST /cases/search HTTP/1.1
    Content-Type: multipart/form-data
    
    --boundary
    Content-Disposition: form-data; name="file"; filename="sighting.jpg"
    Content-Type: image/jpeg
    
    [binary image data]
    --boundary
    Content-Disposition: form-data; name="sighting_age"
    
    28
    --boundary
    Content-Disposition: form-data; name="sighting_gender"
    
    male
    --boundary
    Content-Disposition: form-data; name="sighting_location_lat"
    
    40.7128
    --boundary
    Content-Disposition: form-data; name="sighting_location_lon"
    
    -74.0060
    --boundary--
    """
    
    # Response from /cases/search:
    response_example = {
        "ok": True,
        "top_matches": [
            {
                "person_id": "550e8400-e29b-41d4-a716-446655440000",
                "score": 0.9160,
                "label": "STRONG_MATCH",
                "face_similarity": 0.8800,
                "age_score": 1.0,
                "gender_score": 1.0,
                "proximity_score": 1.0,
            },
            {
                "person_id": "550e8400-e29b-41d4-a716-446655440001",
                "score": 0.7620,
                "label": "POSSIBLE_MATCH",
                "face_similarity": 0.6600,
                "age_score": 1.0,
                "gender_score": 1.0,
                "proximity_score": 1.0,
            },
            {
                "person_id": "550e8400-e29b-41d4-a716-446655440002",
                "score": 0.6850,
                "label": "POSSIBLE_MATCH",
                "face_similarity": 0.8500,
                "age_score": 0.0,
                "gender_score": 0.0,
                "proximity_score": 0.9,
            },
        ],
        "total_candidates": 14,
        "threshold_decision": "strong_match",
    }
    
    return request_example, response_example


# Example 3: Scoring Breakdown
def example_scoring_breakdown():
    """Example of how individual scores are computed"""
    
    from src.services.sighting_search_service import SightingSearchService
    from src.services.milvus_service import MilvusService
    from pymilvus import Collection
    
    # Initialize service
    milvus = MilvusService()
    collection = milvus.get_collection()
    search_service = SightingSearchService(collection)
    
    print("\n=== Scoring Breakdown ===\n")
    
    # Example 1: Age scoring
    print("Age Score Examples:")
    print(f"  Stored: 25, Sighting: 25 → Score: {search_service.compute_age_score(25, 25)}")  # 1.0
    print(f"  Stored: 25, Sighting: 27 → Score: {search_service.compute_age_score(25, 27)}")  # 1.0 (≤2)
    print(f"  Stored: 25, Sighting: 29 → Score: {search_service.compute_age_score(25, 29)}")  # 0.5 (≤5)
    print(f"  Stored: 25, Sighting: 35 → Score: {search_service.compute_age_score(25, 35)}")  # 0.0 (>5)
    
    # Example 2: Gender scoring
    print("\nGender Score Examples:")
    print(f"  Stored: male, Sighting: male → Score: {search_service.compute_gender_score('male', 'male')}")  # (True, 1.0)
    print(f"  Stored: male, Sighting: female → Score: {search_service.compute_gender_score('male', 'female')}")  # (False, 0.0)
    print(f"  Stored: None, Sighting: male → Score: {search_service.compute_gender_score(None, 'male')}")  # (True, 1.0)
    
    # Example 3: Proximity scoring
    print("\nProximity Score Examples:")
    print(f"  Same location → Score: {search_service.compute_proximity_score(40.7128, -74.0060, 40.7128, -74.0060)}")  # 1.0
    print(f"  5 km apart → Score: {search_service.compute_proximity_score(40.7128, -74.0060, 40.7580, -73.9855)}")  # 1.0
    print(f"  10 km apart → Score: {search_service.compute_proximity_score(40.7128, -74.0060, 40.7282, -73.7949)}")  # 0.5
    print(f"  50 km apart → Score: {search_service.compute_proximity_score(40.7128, -74.0060, 40.9538, -73.8740)}")  # 0.0
    
    # Example 4: Composite score
    print("\nComposite Score Calculation (Example):")
    face_sim = 0.88
    age_sc = 1.0
    gender_sc = 1.0
    proximity_sc = 0.5
    
    composite = (0.70 * face_sim + 0.10 * age_sc + 0.10 * gender_sc + 0.10 * proximity_sc)
    print(f"  = 0.70 * {face_sim} + 0.10 * {age_sc} + 0.10 * {gender_sc} + 0.10 * {proximity_sc}")
    print(f"  = {0.70 * face_sim} + {0.10 * age_sc} + {0.10 * gender_sc} + {0.10 * proximity_sc}")
    print(f"  = {composite:.4f}")
    print(f"  → Label: {'STRONG_MATCH' if composite >= 0.85 else 'POSSIBLE_MATCH' if composite >= 0.65 else 'NO_MATCH'}")


# Example 4: Filter Expression Building
def example_filter_expressions():
    """Example of dynamic filter expression building"""
    
    from src.services.sighting_search_service import SightingSearchService
    from src.services.milvus_service import MilvusService
    
    milvus = MilvusService()
    collection = milvus.get_collection()
    search_service = SightingSearchService(collection)
    
    print("\n=== Filter Expression Examples ===\n")
    
    # Example 1: No optional filters
    expr = search_service.build_filter_expression({})
    print(f"No filters: {expr}")
    
    # Example 2: Gender filter
    expr = search_service.build_filter_expression({"gender": "male"})
    print(f"With gender: {expr}")
    
    # Example 3: Age range filter
    expr = search_service.build_filter_expression({"age": 28, "age_tolerance": 5})
    print(f"With age range: {expr}")
    
    # Example 4: All filters
    expr = search_service.build_filter_expression({
        "gender": "female",
        "age": 35,
        "age_tolerance": 10,
    })
    print(f"All filters: {expr}")


# Example 5: Configuration
def example_configuration():
    """Example of customizing Pipeline B configuration"""
    
    from src.services.sighting_search_service import PipelineBConfig
    
    # Default configuration
    default_config = PipelineBConfig()
    print("\n=== Default Configuration ===")
    print(f"  Milvus limit: {default_config.limit}")
    print(f"  Milvus ef: {default_config.ef}")
    print(f"  Face weight: {default_config.face_weight}")
    print(f"  Age weight: {default_config.age_weight}")
    print(f"  Gender weight: {default_config.gender_weight}")
    print(f"  Proximity weight: {default_config.proximity_weight}")
    print(f"  Strong match threshold: {default_config.strong_match_threshold}")
    print(f"  Possible match threshold: {default_config.possible_match_threshold}")
    
    # Custom configuration (stricter matching)
    strict_config = PipelineBConfig(
        face_similarity_threshold=0.60,  # Higher threshold
        strong_match_threshold=0.90,  # Stricter strong match
        possible_match_threshold=0.75,  # Stricter possible match
        face_weight=0.80,  # Higher weight on face similarity
        age_weight=0.05,
        gender_weight=0.05,
        proximity_weight=0.10,
    )
    print("\n=== Strict Configuration ===")
    print(f"  Face similarity threshold: {strict_config.face_similarity_threshold}")
    print(f"  Strong match threshold: {strict_config.strong_match_threshold}")
    print(f"  Face weight: {strict_config.face_weight}")
    print(f"  Weights sum: {strict_config.face_weight + strict_config.age_weight + strict_config.gender_weight + strict_config.proximity_weight}")


if __name__ == "__main__":
    print("=" * 80)
    print("Pipeline B (SEARCH/SIGHTING) - Examples & Documentation")
    print("=" * 80)
    
    # Run examples
    try:
        example_api_request()
        print("\n✓ API Request/Response examples generated")
    except Exception as e:
        print(f"⚠ API examples: {e}")
    
    try:
        example_filter_expressions()
        print("\n✓ Filter expression examples generated")
    except Exception as e:
        print(f"⚠ Filter examples: {e}")
    
    try:
        example_scoring_breakdown()
        print("\n✓ Scoring breakdown examples generated")
    except Exception as e:
        print(f"⚠ Scoring examples: {e}")
    
    try:
        example_configuration()
        print("\n✓ Configuration examples generated")
    except Exception as e:
        print(f"⚠ Configuration examples: {e}")
    
    print("\n" + "=" * 80)
    print("Pipeline B Implementation Summary")
    print("=" * 80)
    print("""
    ✅ IMPLEMENTED:
    
    1. ✓ sighting_search_service.py (NEW)
       - Full Pipeline B search orchestration
       - Filter expression building
       - ANN search with IP metric
       - Composite scoring engine
       - Grouping by person_id
       - Threshold-based classification
       - Complete configuration support
    
    2. ✓ milvus_service.py (UPDATED)
       - Changed from L2 to IP distance metric
       - HNSW index with IP metric configuration
    
    3. ✓ case_models.py (UPDATED)
       - Age score: spec-based (1→<=2, 0.5→<=5, 0→>5)
       - Gender score: strict matching (1→match, 0→no match)
       - Proximity score: Haversine-based (1→<=5km, 0.5→<=20km, 0→>20km)
    
    4. ✓ app.py (UPDATED)
       - /cases/search endpoint refactored to use Pipeline B service
       - Simplified and more maintainable
       - Returns proper JSON structure with breakdown
    
    5. ✓ requirements.txt (UPDATED)
       - Added haversine==2.7.0
    
    🎯 API ENDPOINT:
    
    POST /cases/search
    
    Input:
      - file: sighting image (multipart)
      - sighting_age: int (optional)
      - sighting_gender: str (optional)
      - sighting_location_lat: float (optional)
      - sighting_location_lon: float (optional)
      - limit: int (default 20)
    
    Output:
      {
        "ok": bool,
        "top_matches": [
          {
            "person_id": str,
            "score": float,
            "label": "STRONG_MATCH|POSSIBLE_MATCH|NO_MATCH",
            "face_similarity": float,
            "age_score": float,
            "gender_score": float,
            "proximity_score": float
          }
        ],
        "total_candidates": int,
        "threshold_decision": str
      }
    
    📊 SCORING FORMULA:
    
    final_score = 0.70*face_sim + 0.10*age + 0.10*gender + 0.10*proximity
    
    Thresholds:
    - score >= 0.85 → STRONG_MATCH
    - 0.65 <= score < 0.85 → POSSIBLE_MATCH
    - score < 0.65 → NO_MATCH
    """)
