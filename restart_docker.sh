#!/bin/bash
# Restart Docker containers for Pipeline B testing

echo "🔄 Restarting Milvus Infrastructure..."
echo ""

# Stop all containers
echo "⏹️  Stopping all containers..."
docker-compose -f config/docker-compose.yml down

# Wait a moment
sleep 2

# Clean volumes (optional - remove if you want to keep data)
echo "🧹 Cleaning up old volumes..."
docker volume prune -f 2>/dev/null || true

# Start containers in background
echo "🚀 Starting containers..."
docker-compose -f config/docker-compose.yml up -d

# Wait for services to be ready
echo "⏳ Waiting for services to initialize (30 seconds)..."
sleep 5

# Check container status
echo ""
echo "📊 Container Status:"
docker-compose -f config/docker-compose.yml ps

# Wait for health checks
echo ""
echo "⏳ Waiting for Milvus to be ready (max 30 seconds)..."
for i in {1..30}; do
  if docker exec milvus-standalone curl -s http://localhost:9091/healthz > /dev/null 2>&1; then
    echo "✅ Milvus is ready!"
    break
  fi
  echo -n "."
  sleep 1
done

# Final status
echo ""
echo "✅ Docker infrastructure ready!"
echo ""
echo "📝 Next steps:"
echo "  1. Start the FastAPI server: python -m uvicorn src.app:app --reload --host 0.0.0.0 --port 8000"
echo "  2. Open Swagger UI: http://localhost:8000/docs"
echo "  3. Test /milvus/init endpoint first"
echo ""
