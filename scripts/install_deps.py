#!/usr/bin/env python3
"""Install missing dependencies"""
import subprocess
import sys

deps = [
    'setuptools>=65.0',
]

for dep in deps:
    print(f"Installing {dep}...")
    result = subprocess.run([sys.executable, '-m', 'pip', 'install', dep], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error installing {dep}:")
        print(result.stderr)
        sys.exit(1)
    print(f"✓ Successfully installed {dep}")

print("\n✓ All dependencies installed!")
