#!/bin/bash
# Test Milvus connection fix

echo "🧪 Testing Milvus Connection Fix"
echo "=================================="
echo ""

cd /workspaces/missingperson/backend/engine

# 1. Verify syntax
echo "1️⃣  Checking Python syntax..."
python -m py_compile src/services/milvus_service.py src/app.py 2>&1
if [ $? -ne 0 ]; then
    echo "❌ Syntax error!"
    exit 1
fi
echo "✅ Syntax OK"
echo ""

# 2. Test imports
echo "2️⃣  Testing imports..."
python << 'PYEOF'
try:
    from src.services.milvus_service import MilvusService
    from src.app import app
    print("✅ Imports OK")
except Exception as e:
    print(f"❌ Import error: {e}")
    exit(1)
PYEOF

if [ $? -ne 0 ]; then
    exit 1
fi
echo ""

# 3. Test MilvusService initialization
echo "3️⃣  Testing MilvusService initialization..."
python << 'PYEOF'
import sys
import os
from dotenv import load_dotenv

load_dotenv()

# Mock the connection for testing
from unittest.mock import patch, MagicMock

try:
    from src.services.milvus_service import MilvusService
    
    # Create service instance (doesn't connect yet - lazy connection)
    service = MilvusService()
    print("✅ MilvusService created (lazy initialization)")
    
    # Test connection method exists and is callable
    assert hasattr(service, '_ensure_connected'), "Missing _ensure_connected method"
    assert callable(service._ensure_connected), "_ensure_connected is not callable"
    print("✅ Connection method is ready")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
PYEOF

if [ $? -ne 0 ]; then
    exit 1
fi
echo ""

echo "=================================="
echo "✅ All tests passed!"
echo ""
echo "📝 Next steps:"
echo "   1. Run: bash full_startup.sh"
echo "   2. Server should start and Milvus will connect on first use"
echo "   3. Open http://localhost:8000/docs"
echo "   4. Call POST /milvus/init"
