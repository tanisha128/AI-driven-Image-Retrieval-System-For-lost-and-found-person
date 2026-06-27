#!/bin/bash
# Quick verification that system is ready

echo "🔍 Verifying Pipeline B System..."
echo ""

cd /workspaces/missingperson/backend/engine

# Check Python syntax
echo "1️⃣  Checking Python syntax..."
python -m py_compile src/app.py src/services/milvus_service.py 2>&1
if [ $? -eq 0 ]; then
    echo "   ✅ Python syntax OK"
else
    echo "   ❌ Python syntax error - see above"
    exit 1
fi
echo ""

# Check imports
echo "2️⃣  Checking Python imports..."
python -c "from src.app import app; print('   ✅ App imports OK')" 2>&1
if [ $? -ne 0 ]; then
    echo "   ❌ Import error - see above"
    exit 1
fi
echo ""

# Check Docker containers
echo "3️⃣  Checking Docker containers..."
MILVUS=$(docker ps --filter "name=milvus-standalone" --filter "status=running" --quiet | wc -l)
POSTGRES=$(docker ps --filter "name=engine-postgres" --filter "status=running" --quiet | wc -l)
MINIO=$(docker ps --filter "name=milvus-minio" --filter "status=running" --quiet | wc -l)
ETCD=$(docker ps --filter "name=milvus-etcd" --filter "status=running" --quiet | wc -l)

[ $MILVUS -gt 0 ] && echo "   ✅ Milvus running" || echo "   ❌ Milvus NOT running"
[ $POSTGRES -gt 0 ] && echo "   ✅ PostgreSQL running" || echo "   ❌ PostgreSQL NOT running"
[ $MINIO -gt 0 ] && echo "   ✅ MinIO running" || echo "   ❌ MinIO NOT running"
[ $ETCD -gt 0 ] && echo "   ✅ etcd running" || echo "   ❌ etcd NOT running"
echo ""

if [ $MILVUS -eq 0 ] || [ $POSTGRES -eq 0 ]; then
    echo "⚠️  Some containers not running. Run: bash restart_docker.sh"
    exit 1
fi

echo "4️⃣  Checking port 8000..."
if lsof -i :8000 > /dev/null 2>&1; then
    echo "   ⚠️  Port 8000 is in use"
    echo "   Run: pkill -f uvicorn"
else
    echo "   ✅ Port 8000 is free"
fi
echo ""

echo "✅ System is ready to start!"
echo ""
echo "Next: Run 'bash full_startup.sh'"
