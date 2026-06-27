#!/bin/bash
# Diagnose why server isn't responding

echo "🔍 Diagnosing Server Issues..."
echo ""

# Check if FastAPI is running
echo "1️⃣  Checking if FastAPI server is running..."
PS_OUTPUT=$(ps aux | grep -E "uvicorn|python.*app" | grep -v grep)

if [ -z "$PS_OUTPUT" ]; then
    echo "❌ FastAPI server is NOT running"
    echo ""
    echo "Starting server now..."
    
    # Kill any lingering processes on port 8000
    echo "Freeing port 8000..."
    lsof -ti :8000 | xargs kill -9 2>/dev/null || true
    sleep 2
    
    # Start server without blocking
    echo "Starting FastAPI server (no output capture - check browser at http://localhost:8000/docs)..."
    cd /workspaces/missingperson/backend/engine
    python -m uvicorn src.app:app --host 0.0.0.0 --port 8000 &
    
    echo ""
    echo "⏳ Waiting 5 seconds for server to start..."
    sleep 5
else
    echo "✅ FastAPI server is running:"
    echo "$PS_OUTPUT"
fi

echo ""

# Check if port 8000 is listening
echo "2️⃣  Checking if port 8000 is listening..."
if nc -z localhost 8000 2>/dev/null; then
    echo "✅ Port 8000 is listening"
else
    echo "❌ Port 8000 is NOT listening"
    echo "   This means the server crashed or didn't start"
fi

echo ""

# Check Docker containers
echo "3️⃣  Checking Docker containers..."
docker ps --format "table {{.Names}}\t{{.Status}}" | grep -E "milvus|postgres|minio" || echo "❌ Some containers missing"

echo ""

# Test with curl
echo "4️⃣  Testing /health endpoint..."
curl -s http://localhost:8000/health | python -m json.tool || echo "❌ No response from /health"

echo ""
echo "📝 Next: Try opening http://localhost:8000/docs in browser"
