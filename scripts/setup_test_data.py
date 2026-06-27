#!/usr/bin/env python3
"""
Pipeline B - Test Data Setup Script

Generates test images and data to demo Pipeline B search in Swagger.
Run this to populate the database with sample cases before testing.

Usage:
    python scripts/setup_test_data.py
"""

import asyncio
import os
from pathlib import Path
from uuid import uuid4
import io

async def setup_test_data():
    """Setup test database with sample cases"""
    
    try:
        # Try to import PIL for image generation
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("❌ PIL not installed. Install with: pip install Pillow")
        return False
    
    try:
        from src.services.milvus_service import MilvusService
        from src.db.session import init_db, get_db, AsyncSessionLocal
        from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
        from src.db.models import Person, Location, Base
        from src.face_recognition import recognize_face_from_raw
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    
    print("🔧 Setting up test data for Pipeline B...\n")
    
    # Step 1: Initialize Milvus
    print("1️⃣  Initializing Milvus...")
    try:
        milvus = MilvusService()
        if not milvus.collection_exists():
            milvus.create_collection()
            print("   ✓ Milvus collection created")
        else:
            print("   ✓ Milvus collection already exists")
    except Exception as e:
        print(f"   ❌ Milvus initialization failed: {e}")
        return False
    
    # Step 2: Initialize PostgreSQL
    print("\n2️⃣  Initializing PostgreSQL...")
    try:
        await init_db()
        print("   ✓ PostgreSQL initialized")
    except Exception as e:
        print(f"   ⚠️  PostgreSQL init: {e}")
    
    # Step 3: Generate test images
    print("\n3️⃣  Generating test images...")
    test_images = {}
    
    test_cases = [
        {
            "name": "John Doe",
            "age": 28,
            "gender": "M",
            "lat": 40.7128,
            "lon": -74.0060,
            "location": "New York City",
            "color": (100, 150, 200),
        },
        {
            "name": "Jane Smith",
            "age": 24,
            "gender": "F",
            "lat": 34.0522,
            "lon": -118.2437,
            "location": "Los Angeles",
            "color": (150, 100, 200),
        },
        {
            "name": "Bob Johnson",
            "age": 35,
            "gender": "M",
            "lat": 41.8781,
            "lon": -87.6298,
            "location": "Chicago",
            "color": (200, 100, 100),
        },
        {
            "name": "Alice Williams",
            "age": 31,
            "gender": "F",
            "lat": 29.7604,
            "lon": -95.3698,
            "location": "Houston",
            "color": (100, 200, 100),
        },
        {
            "name": "Charlie Brown",
            "age": 26,
            "gender": "M",
            "lat": 39.7392,
            "lon": -104.9903,
            "location": "Denver",
            "color": (200, 200, 100),
        },
    ]
    
    # Generate synthetic images with text tags
    for case in test_cases:
        try:
            # Generate synthetic image
            img = Image.new('RGB', (300, 300), color=(200, 200, 200))
            draw = ImageDraw.Draw(img)
            
            # Draw colored rectangle to simulate face
            box_color = case["color"]
            draw.rectangle([50, 50, 250, 250], fill=box_color, outline=(0, 0, 0), width=2)
            
            # Add text label
            text = f"{case['name']}\n{case['age']} yo {case['gender']}"
            draw.text((100, 130), text, fill=(0, 0, 0))
            
            # Save to bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='JPEG')
            test_images[case["name"]] = img_bytes.getvalue()
            
            print(f"   ✓ Generated image for {case['name']}")
        except Exception as e:
            print(f"   ⚠️  Failed to generate image for {case['name']}: {e}")
    
    # Step 4: Store test cases
    print("\n4️⃣  Storing test cases in database...")
    
    # Initialize database session
    try:
        from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
        engine = create_async_engine(
            os.getenv(
                "DATABASE_URL",
                "postgresql+asyncpg://postgres:postgres@localhost/missingperson"
            )
        )
        AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
        db = AsyncSessionLocal()
    except Exception as e:
        print(f"   ⚠️  Database connection: {e}")
        db = None
    
    stored_count = 0
    for case in test_cases:
        try:
            # Create person record
            if db:
                person = Person(
                    record_type="missing",
                    full_name=case["name"],
                    gender=case["gender"].lower(),
                    reported_age=case["age"],
                )
                db.add(person)
                await db.flush()
                
                # Add location
                location = Location(
                    person_id=person.person_id,
                    location_type="last_seen",
                    latitude=case["lat"],
                    longitude=case["lon"],
                    address=case["location"],
                )
                db.add(location)
                await db.commit()
                
                person_id = str(person.person_id)
            else:
                person_id = str(uuid4())

            gender_value = case["gender"].strip().lower()
            if gender_value in ("m", "male"):
                gender_value = "male"
            elif gender_value in ("f", "female"):
                gender_value = "female"
            elif gender_value in ("other", "nonbinary", "non-binary", "nb"):
                gender_value = "other"
            else:
                gender_value = "unknown"
            
            # Generate fake embedding (for demo purposes)
            import numpy as np
            embedding = np.random.randn(128).astype(np.float32)
            embedding = embedding / np.linalg.norm(embedding)
            
            # Store in Milvus
            milvus_id = milvus.insert_case(
                person_id=person_id,
                embedding=embedding.tolist(),
                source_type="CASE",
                is_active=True,
                gender=gender_value,
                age=case["age"],
                latitude=case["lat"],
                longitude=case["lon"],
            )
            
            print(f"   ✓ Stored {case['name']} (ID: {person_id})")
            stored_count += 1
            
        except Exception as e:
            print(f"   ❌ Failed to store {case['name']}: {e}")
    
    # Step 5: Summary
    print(f"\n✅ Test data setup complete!")
    print(f"   • Milvus collection: initialized")
    print(f"   • Test cases stored: {stored_count}")
    print(f"   • Database ready: ✓")
    print(f"\n📍 Next steps:")
    print(f"   1. Start server: python -m uvicorn src.app:app --reload")
    print(f"   2. Open Swagger: http://localhost:8000/docs")
    print(f"   3. Test POST /cases/search endpoint")
    print(f"\n" + "="*60)
    
    if db:
        await db.close()
    
    return True


if __name__ == "__main__":
    print("="*60)
    print("Pipeline B - Test Data Setup")
    print("="*60)
    print()
    
    try:
        result = asyncio.run(setup_test_data())
        if result:
            exit(0)
        else:
            exit(1)
    except KeyboardInterrupt:
        print("\n\n❌ Setup interrupted by user")
        exit(1)
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
