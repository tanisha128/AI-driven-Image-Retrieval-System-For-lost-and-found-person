#!/usr/bin/env python3
"""Diagnostic script to test all imports step by step"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

print("=" * 60)
print("DIAGNOSTIC: Testing import chain")
print("=" * 60)

steps = [
    ("Python core", lambda: True),
    ("pydantic", lambda: __import__('pydantic')),
    ("fastapi", lambda: __import__('fastapi')),
    ("pymilvus", lambda: __import__('pymilvus')),
    ("src.validator", lambda: __import__('src.validator')),
    ("src.face_detector", lambda: __import__('src.face_detector')),
    ("src.face_recognition", lambda: __import__('src.face_recognition')),
    ("src.models.case_models", lambda: __import__('src.models.case_models')),
    ("src.services.milvus_service", lambda: __import__('src.services.milvus_service')),
    ("src.app", lambda: __import__('src.app')),
]

for name, func in steps:
    try:
        result = func()
        print(f"✓ {name}")
    except Exception as e:
        print(f"✗ {name}: {e}")
        import traceback
        traceback.print_exc()
        print("\nStopping here - fix this error first")
        sys.exit(1)

print("\n" + "=" * 60)
print("SUCCESS: All imports working!")
print("=" * 60)
