#!/bin/bash
# Clean up port 8000 and start the FastAPI server

echo "🔍 Checking for processes on port 8000..."
PID=$(lsof -t -i :8000 2>/dev/null)

if [ -n "$PID" ]; then
    echo "⚠️  Found process $PID using port 8000. Killing it..."
    kill -9 $PID 2>/dev/null
    sleep 1
    echo "✅ Process killed"
else
    echo "✅ Port 8000 is free"
fi

echo ""
echo "🚀 Starting FastAPI server..."
echo "   Swagger UI: http://localhost:8000/docs"
echo "   ReDoc: http://localhost:8000/redoc"
echo ""

python -m uvicorn src.app:app --reload --host 0.0.0.0 --port 8000
