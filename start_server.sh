#!/bin/bash
# Startup script for testing Pipeline B in Swagger

set -e

echo "================================"
echo "Pipeline B - Swagger API Tester"
echo "================================"
echo ""
echo "Starting FastAPI server..."
echo "Server will be available at: http://localhost:8000"
echo "Swagger UI: http://localhost:8000/docs"
echo "ReDoc: http://localhost:8000/redoc"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

# Run from repository root (script directory)
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️ Warning: .env file not found, using defaults"
    echo "Expected .env variables:"
    echo "  MILVUS_HOST=localhost"
    echo "  MILVUS_PORT=19530"
    echo ""
fi

# Start the server
exec python -m uvicorn src.app:app --host 0.0.0.0 --port 8000 --reload
