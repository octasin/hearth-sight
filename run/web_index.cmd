@echo off
chcp 65001 >nul
cd /d "D:\code\hearth-sight"

echo Hearthstone Card Tools
echo http://localhost:8000/web/index.html
echo.

REM Kill stale uvicorn processes on port 8000
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000.*LISTENING"') do (
    echo Killing stale server PID %%a ...
    taskkill /F /PID %%a >nul 2>&1
)
timeout /t 4 /nobreak >nul

start "" http://localhost:8000/web/index.html
uv run uvicorn src.server.main:app --port 8000
pause
