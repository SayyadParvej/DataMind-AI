@echo off
setlocal

cd /d "%~dp0"

title DataMind AI Backend

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Python virtual environment not found.
    echo Create it using: py -3.12 -m venv .venv
    exit /b 1
)

if not exist ".env" (
    echo ERROR: Backend environment configuration not found.
    echo Create .env using .env.example.
    exit /b 1
)

if not defined HOST set "HOST=127.0.0.1"
if not defined PORT set "PORT=8000"

echo.
echo ==========================================
echo DataMind AI Backend v1.0.0
echo ==========================================
echo Server: http://%HOST%:%PORT%
echo Workers: 1
echo ==========================================
echo.

".venv\Scripts\python.exe" -m uvicorn app.main:app ^
    --host "%HOST%" ^
    --port "%PORT%" ^
    --workers 1 ^
    --timeout-keep-alive 5 ^
    --timeout-graceful-shutdown 30

set "EXIT_CODE=%ERRORLEVEL%"

endlocal & exit /b %EXIT_CODE%