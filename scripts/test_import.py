#!/usr/bin/env python3
"""Test if app can be imported without errors"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

try:
    from src.app import app
    print("✓ App imported successfully!")
    print(f"✓ App title: {app.title}")
    print(f"✓ App version: {app.version}")
except Exception as e:
    print(f"✗ Import failed: {e}")
    import traceback
    traceback.print_exc()
