@echo off
echo ==========================================
echo Pipeline B - Windows Startup Script
echo ==========================================
echo.

:: Step 1: Check Docker
echo [Step 1/4] Checking Docker containers...
docker ps >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Docker is not running. Please start Docker Desktop and try again.
    exit /b 1
)
echo OK: Docker is running.
echo.

:: Step 2: Configuration
echo [Step 2/4] Checking configuration...
if not exist .env (
    echo Creating .env from .env.example...
    copy .env.example .env
)
echo OK: Configuration ready.
echo.

:: Step 3: Startup Info
echo [Step 3/4] Server startup information:
echo.
echo FastAPI Server: http://localhost:8000
echo Swagger UI:   http://localhost:8000/docs
echo.
echo (Press Ctrl+C to stop the server)
echo.

:: Step 4: Start Server
echo [Step 4/4] Starting FastAPI server...
python -m uvicorn src.app:app --host 0.0.0.0 --port 8000
