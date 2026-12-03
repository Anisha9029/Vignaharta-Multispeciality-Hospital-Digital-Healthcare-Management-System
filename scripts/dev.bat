@echo off
REM ============================================================================
REM  Vighnaharta HMS - DEV (starts backend + frontend)
REM  Applies DB migrations and seeds demo data before starting the servers.
REM ============================================================================
setlocal
title VMH HMS - Dev

cd /d "%~dp0\.."
set ROOT=%CD%
set BACKEND=%ROOT%\backend
set FRONTEND=%ROOT%\frontend
set PY=%BACKEND%\.venv\Scripts\python.exe

if not exist "%PY%" (
    echo  ERROR: backend environment missing. Run scripts\setup.bat first.
    exit /b 1
)

echo.
echo  [1/4] Applying database migrations...
cd /d "%BACKEND%"
"%PY%" -m app.db.migrate
if errorlevel 1 (
    echo        ERROR: migrations failed. Is MySQL running?
    pause
    exit /b 1
)

echo  [2/4] Seeding demo data ^(safe to re-run^)...
"%PY%" -m app.db.seed.seed
if errorlevel 1 (
    echo        WARNING: seeding failed - continuing anyway.
)

echo  [3/4] Starting backend on http://127.0.0.1:8000 ...
start "VMH Backend :8000" cmd /k "cd /d "%BACKEND%" && ".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

echo  [4/4] Starting frontend on http://127.0.0.1:5174 ...
start "VMH Frontend :5174" cmd /k "cd /d "%FRONTEND%" && npm run dev"

echo.
echo  ================================================================
echo   Backend  : http://127.0.0.1:8000  ^(/docs disabled unless DEBUG=true^)
echo   Frontend : http://127.0.0.1:5174/login
echo   Demo identifiers (password supplied by your administrator):
echo     admin ^| doctor1 ^| doctor2 ^| nurse1 ^| nurse2 ^| pharma1 ^| patient1
echo  ================================================================
echo.
pause
