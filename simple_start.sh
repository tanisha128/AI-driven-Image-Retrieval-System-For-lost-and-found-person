#!/bin/bash
# Simple server startup (non-blocking version)

echo "🚀 Starting Pipeline B System (Simple Version)"
echo ""

# Run from repository root (script directory)
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

# Step 1: Kill any old process on port 8000
echo "1️⃣  Freeing port 8000..."
pkill -f "uvicorn.*8000" 2>/dev/null || true
lsof -ti :8000 | xargs kill -9 2>/dev/null || true
sleep 1
echo "✅ Port freed"
echo ""

# Step 2: Check Docker is running
echo "2️⃣  Checking Docker containers..."
MILVUS=$(docker ps -q -f "name=milvus-standalone" 2>/dev/null | wc -l)
if [ $MILVUS -eq 0 ]; then
    echo "⚠️  Milvus not running. Use: docker-compose -f config/docker-compose.yml up -d"
    exit 1
fi
echo "✅ Docker containers running"
echo ""

# Step 3: Start server (background process)
echo "3️⃣  Starting FastAPI server..."
python -m uvicorn src.app:app --host 0.0.0.0 --port 8000 > /tmp/uvicorn.log 2>&1 &
SERVER_PID=$!
echo "   Process ID: $SERVER_PID"
sleep 2

# Step 4: Check if it started
if kill -0 $SERVER_PID 2>/dev/null; then
    echo "✅ Server started successfully"
else
    echo "❌ Server failed to start"
    echo ""
    echo "📋 Log output:"
    tail -20 /tmp/uvicorn.log
    exit 1
fi

echo ""
echo "================================"
echo "✅ Server is running!"
echo "================================"
echo ""
echo "🌐 Access points:"
echo "   API: http://localhost:8000"
echo "   Swagger UI: http://localhost:8000/docs"
echo "   ReDoc: http://localhost:8000/redoc"
echo ""
echo "📝 Test sequence:"
echo "   1. Open http://localhost:8000/docs"
echo "   2. Try GET /health"
echo "   3. Try POST /milvus/init (may take 10-45 seconds)"
echo "   4. Upload test cases with POST /cases/store"
echo "   5. Search with POST /cases/search"
echo ""
echo "📋 Server logs: tail -f /tmp/uvicorn.log"
echo ""
echo "⚠️  Don't close this terminal!"
echo ""

# Keep the script running so terminal doesn't close
wait $SERVER_PID
