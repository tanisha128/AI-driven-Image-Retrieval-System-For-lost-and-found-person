# URGENT: setuptools Installation Required

## Problem
The `pymilvus` package requires `setuptools` to provide the `pkg_resources` module. This is missing in the current environment.

## Error
```
ModuleNotFoundError: No module named 'pkg_resources'
```

## Solution
Run this command in your terminal:

```bash
python3 -m pip install setuptools>=65.0
```

## Then verify it works:
```bash
python3 scripts/diagnose.py
```

Once setuptools is installed, the diagnostic should pass and then you can start the server:

```bash
python3 -m uvicorn src.app:app --host 0.0.0.0 --port 8000 --no-reload
```

## Why this happened
The `setuptools` package was not included in requirements.txt. It has been added now, but needs to be installed manually due to tool limitations. Updated requirements.txt includes:

```
setuptools>=65.0
```

