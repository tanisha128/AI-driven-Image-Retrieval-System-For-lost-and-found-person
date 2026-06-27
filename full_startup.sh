#!/bin/bash
# Complete startup guide for Pipeline B system

set -e  # Exit on error

echo "=========================================="
echo "Pipeline B - Complete System Startup"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Run from repository root (script directory)
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO_ROOT"

# Step 1: Check if Docker containers are running
echo -e "${BLUE}[Step 1/5]${NC} Checking Docker containers..."
MILVUS_RUNNING=$(docker ps --filter "name=milvus-standalone" --filter "status=running" --quiet | wc -l)
POSTGRES_RUNNING=$(docker ps --filter "name=engine-postgres" --filter "status=running" --quiet | wc -l)

if [ $MILVUS_RUNNING -eq 0 ] || [ $POSTGRES_RUNNING -eq 0 ]; then
    echo -e "${YELLOW}⚠️  Docker containers not running. Starting them...${NC}"
    bash restart_docker.sh
    echo ""
fi

echo -e "${GREEN}✅ Docker containers are running${NC}"
echo ""

# Step 2: Kill any process on port 8000
echo -e "${BLUE}[Step 2/5]${NC} Freeing port 8000..."
PID=$(lsof -t -i :8000 2>/dev/null || echo "")
if [ -n "$PID" ]; then
    echo -e "${YELLOW}   Killing process $PID${NC}"
    kill -9 $PID 2>/dev/null || true
    sleep 1
fi
echo -e "${GREEN}✅ Port 8000 is free${NC}"
echo ""

# Step 3: Check .env file
echo -e "${BLUE}[Step 3/5]${NC} Checking configuration..."
if [ ! -f .env ]; then
    echo -e "${YELLOW}   Creating .env from .env.example${NC}"
    cp .env.example .env
fi
echo -e "${GREEN}✅ Configuration ready${NC}"
echo ""

# Step 4: Start the FastAPI server
echo -e "${BLUE}[Step 4/5]${NC} Starting FastAPI server..."
echo -e "${YELLOW}   Command: python -m uvicorn src.app:app --host 0.0.0.0 --port 8000${NC}"
echo -e "${YELLOW}   (reload disabled for stability)${NC}"
echo ""

# Step 5: Display startup info
echo -e "${BLUE}[Step 5/5]${NC} Server startup information:"
echo ""
echo -e "${GREEN}✅ FastAPI Server${NC}"
echo "   🌐 API: http://localhost:8000"
echo "   📚 Swagger UI: http://localhost:8000/docs"
echo "   📖 ReDoc: http://localhost:8000/redoc"
echo ""
echo -e "${GREEN}✅ Backend Services${NC}"
echo "   🔄 Milvus Vector DB: localhost:19530"
echo "   📊 PostgreSQL: localhost:5432"
echo "   🪣 MinIO: http://localhost:9000"
echo ""
echo -e "${YELLOW}⏳ Service Initialization${NC}"
echo "   - Milvus connects on first use (lazy connection)"
echo "   - PostgreSQL connects on first use"
echo "   - Check /health endpoint to verify readiness"
echo ""
echo -e "${YELLOW}📝 First Test Steps${NC}"
echo "   1. Open http://localhost:8000/docs in browser"
echo "   2. Call GET /health (should show services status)"
echo "   3. Call POST /milvus/init (initialize Milvus collection)"
echo "   4. Upload test cases and search"
echo ""
echo "=========================================="
echo ""

# Start the server without --reload for stability
exec python -m uvicorn src.app:app --host 0.0.0.0 --port 8000
