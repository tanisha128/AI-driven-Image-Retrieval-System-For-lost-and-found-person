#!/usr/bin/env python3
"""
DEMO: Complete Missing Person Face Search Workflow
Shows both PIPELINE A (Store) and PIPELINE B (Search)
"""

import base64
import json
from pathlib import Path
import sys

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.test_photo_requirements import make_test_person_photos, make_test_sighting_photos

# Configuration
API_URL = "http://localhost:8000"
HEALTH_CHECK = f"{API_URL}/health"
INIT_MILVUS = f"{API_URL}/milvus/init"
STORE_CASE = f"{API_URL}/cases/store"
SEARCH_SIGHTING = f"{API_URL}/cases/search"
CASE_INFO = f"{API_URL}/cases/info"

def check_server():
    """Check if server is running"""
    try:
        r = requests.get(HEALTH_CHECK, timeout=2)
        print("✓ Server is running")
        return True
    except:
        print("✗ Server is NOT running. Start it with:")
        print("  python3 -m uvicorn src.app:app --host 0.0.0.0 --port 8000 --reload")
        return False

def init_milvus():
    """Initialize Milvus collection"""
    print("\n" + "="*60)
    print("STEP 1: Initialize Milvus Collection")
    print("="*60)
    try:
        r = requests.post(INIT_MILVUS, json={})
        if r.status_code == 200:
            print("✓ Milvus collection initialized")
            print(f"  Response: {r.json()}")
            return True
        else:
            print(f"✗ Error: {r.status_code}")
            print(f"  {r.text}")
            return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def pipeline_a_store_case():
    """PIPELINE A: Store missing person case"""
    print("\n" + "="*60)
    print("PIPELINE A: STORE MISSING PERSON")
    print("="*60)
    
    # Generate synthetic test photos
    print("\n1. Generating synthetic missing person photos...")
    photos = make_test_person_photos(count=1)
    test_photo = photos[0]
    print(f"   ✓ Generated photo: {len(test_photo)} bytes")
    
    # Prepare request
    case_data = {
        "person_id": "",
        "name": "John Doe",
        "age": 35,
        "gender": "Male",
        "location": "40.7128,-74.0060",  # NYC: latitude, longitude
        "description": "Last seen wearing blue jacket",
        "photo": test_photo  # base64 encoded
    }
    
    print("\n2. Storing case in Milvus...")
    person_id_label = case_data["person_id"] or "(auto)"
    print(f"   Person ID: {person_id_label}")
    print(f"   Name: {case_data['name']}")
    print(f"   Age: {case_data['age']}, Gender: {case_data['gender']}")
    print(f"   Location: {case_data['location']}")
    print(f"   Description: {case_data['description']}")
    
    try:
        r = requests.post(STORE_CASE, json=case_data)
        if r.status_code == 200:
            result = r.json()
            print("   ✓ Case stored successfully!")
            print(f"   Response: {json.dumps(result, indent=2)}")
            return result
        else:
            print(f"   ✗ Error: {r.status_code}")
            print(f"   {r.text}")
            return None
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return None

def pipeline_b_search_sighting(person_id):
    """PIPELINE B: Search for sighting"""
    print("\n" + "="*60)
    print("PIPELINE B: SEARCH SIGHTING")
    print("="*60)
    
    # Generate synthetic sighting photos
    print("\n1. Generating synthetic sighting photos...")
    photos = make_test_sighting_photos(count=1)
    test_photo = photos[0]
    print(f"   ✓ Generated photo: {len(test_photo)} bytes")
    
    # Prepare request
    search_data = {
        "photo": test_photo,
        "sighting_location": "40.7150,-74.0100",  # Nearby location
        "sighting_time": "2026-05-04T10:30:00Z"
    }
    
    print("\n2. Searching database for matches...")
    print(f"   Sighting Location: {search_data['sighting_location']}")
    print(f"   Sighting Time: {search_data['sighting_time']}")
    
    try:
        r = requests.post(SEARCH_SIGHTING, json=search_data)
        if r.status_code == 200:
            result = r.json()
            print("   ✓ Search completed!")
            print(f"\n   Results:")
            print(json.dumps(result, indent=2))
            
            # Parse results
            if result.get("matches"):
                print(f"\n   Found {len(result['matches'])} match(es):")
                for i, match in enumerate(result["matches"], 1):
                    print(f"   \n   Match #{i}:")
                    print(f"     Person ID: {match.get('person_id')}")
                    print(f"     Name: {match.get('name')}")
                    print(f"     Composite Score: {match.get('composite_score'):.4f}")
                    print(f"     Decision: {match.get('decision')}")
                    print(f"     Details:")
                    for k, v in match.get('details', {}).items():
                        print(f"       {k}: {v}")
            else:
                print("   No matches found in database")
            
            return result
        else:
            print(f"   ✗ Error: {r.status_code}")
            print(f"   {r.text}")
            return None
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return None

def view_database_info():
    """View database information"""
    print("\n" + "="*60)
    print("DATABASE INFO")
    print("="*60)
    
    try:
        r = requests.get(CASE_INFO)
        if r.status_code == 200:
            result = r.json()
            print(f"Total cases in database: {len(result.get('cases', []))}")
            if result.get('cases'):
                print("\nStored cases:")
                for case in result['cases']:
                        print(f"  - {case.get('person_id')}")
            return result
        else:
            print(f"✗ Error: {r.status_code}")
            return None
    except Exception as e:
        print(f"✗ Error: {e}")
        return None

def main():
    """Run complete demo workflow"""
    print("\n" + "="*60)
    print("MISSING PERSON FACE SEARCH - COMPLETE DEMO")
    print("="*60)
    print("\nThis demo shows:")
    print("  1. Milvus initialization")
    print("  2. PIPELINE A: Storing a missing person case")
    print("  3. PIPELINE B: Searching for sightings")
    print("  4. Results with composite scoring\n")
    
    # Step 0: Check server
    if not check_server():
        return
    
    # Step 1: Initialize Milvus
    if not init_milvus():
        return
    
    # Step 2: Store a case (PIPELINE A)
    store_result = pipeline_a_store_case()
    if not store_result:
        return
    person_id = store_result.get("person_id")
    
    # Step 3: Search for sighting (PIPELINE B)
    pipeline_b_search_sighting(person_id)
    
    # Step 4: View database
    view_database_info()
    
    print("\n" + "="*60)
    print("DEMO COMPLETE!")
    print("="*60)
    print("\nNext steps:")
    print("  - Test with real photos: Replace synthetic photos with actual images")
    print("  - Run integration tests: pytest tests/test_milvus_integration.py -v")
    print("  - Access API docs: http://localhost:8000/docs")
    print()

if __name__ == "__main__":
    main()
