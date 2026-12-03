@echo off
REM ============================================================================
REM  Vighnaharta HMS - SETUP (one-time)
REM  Creates the venv, installs backend + frontend deps, prepares the DB.
REM  Safe to re-run: every step is idempotent.
REM ============================================================================
setlocal
title VMH HMS - Setup

cd /d "%~dp0\.."
set ROOT=%CD%
set BACKEND=%ROOT%\backend
set FRONTEND=%ROOT%\frontend
set PY=%BACKEND%\.venv\Scripts\python.exe

echo.
echo  ================================================================
echo   Vighnaharta HMS - Setup
echo  ================================================================
echo.

REM ---- 1. Backend virtualenv -------------------------------------------------
echo  [1/4] Python virtual environment...
if not exist "%PY%" (
    python -m venv "%BACKEND%\.venv"
    if errorlevel 1 (
        echo        ERROR: could not create the venv. Is Python 3.11+ installed?
        exit /b 1
    )
    echo        Virtual environment created.
) else (
    echo        Virtual environment already exists.
)

REM ---- 2. Backend dependencies ------------------------------------------------
echo  [2/4] Backend Python packages...
"%PY%" -c "import fastapi, sqlalchemy, alembic" >nul 2>&1
if errorlevel 1 (
    "%PY%" -m pip install --quiet --upgrade pip
    "%PY%" -m pip install --quiet -r "%BACKEND%\requirements.txt"
    if errorlevel 1 (
        echo        ERROR: pip install failed. Internet is needed for this one step.
        exit /b 1
    )
    echo        Packages installed.
) else (
    echo        Packages already installed.
)

REM ---- 3. .env ------------------------------------------------------------------
echo  [3/4] Environment file...
if not exist "%BACKEND%\.env" (
    copy "%BACKEND%\.env.example" "%BACKEND%\.env" >nul
    echo        Created backend\.env from .env.example
) else (
    echo        backend\.env already exists (left untouched).
)

REM ---- 4. Frontend dependencies -------------------------------------------------
echo  [4/4] Frontend packages...
if not exist "%FRONTEND%\node_modules" (
    cd /d "%FRONTEND%"
    call npm install --no-audit --no-fund
    if errorlevel 1 (
        echo        ERROR: npm install failed. Internet is needed for this one step.
        exit /b 1
    )
    echo        Packages installed.
) else (
    echo        node_modules already present.
)

echo.
echo  ================================================================
echo   Setup complete.
echo   Next: run scripts\dev.bat  (or double-click START_HERE.bat)
echo  ================================================================
echo.
pause
