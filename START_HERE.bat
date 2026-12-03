@echo off
REM ============================================================================
REM  Vighnaharta Multispeciality Hospital - ONE-CLICK STARTER
REM  1. MySQL (XAMPP, explicit my.ini)  2. Database + Alembic migrations
REM  3. Idempotent demo seed  4. Backend FastAPI :8000
REM  5. Frontend Vite :5174  6. Browser opens to the login page
REM  The chatbot is rule-based: no Ollama or external AI service is required.
REM ============================================================================
setlocal EnableDelayedExpansion
title VMH Hospital - Starting...
cd /d "%~dp0"

set ROOT=%~dp0
set BACKEND=%ROOT%backend
set FRONTEND=%ROOT%frontend
set MYSQL=C:\xampp\mysql\bin\mysql.exe
set MYSQLD=C:\xampp\mysql\bin\mysqld.exe
set MYINI=C:\xampp\mysql\bin\my.ini
set PY=%BACKEND%\.venv\Scripts\python.exe

echo.
echo  ================================================================
echo   Vighnaharta Multispeciality Hospital - Rahuri
echo   "A smart, secure and intelligent healthcare system..."
echo  ================================================================
echo.

REM ---- Step 1: MySQL ---------------------------------------------------------
echo  [1/7] Checking MySQL...
if not exist "%MYSQL%" (
    echo        ERROR: mysql client not found at %MYSQL%
    echo        Install XAMPP, then double-click this file again.
    pause
    exit /b 1
)
"%MYSQL%" -u root -e "SELECT 1;" >nul 2>&1
if errorlevel 1 (
    echo        MySQL is down - starting XAMPP MySQL with my.ini...
    if not exist "%MYSQLD%" (
        echo        ERROR: mysqld not found at %MYSQLD%
        pause
        exit /b 1
    )
    if not exist "%MYINI%" (
        echo        ERROR: MySQL config not found at %MYINI%
        echo        Start MySQL from XAMPP Control Panel once, then retry.
        pause
        exit /b 1
    )
    start "VMH MySQL" /min "%MYSQLD%" --defaults-file="%MYINI%" --console
    echo        Waiting for MySQL to accept connections...
    for /L %%i in (1,1,45) do (
        timeout /t 2 /nobreak >nul
        "%MYSQL%" -u root -e "SELECT 1;" >nul 2>&1
        if not errorlevel 1 goto :mysql_up
    )
    echo        ERROR: MySQL did not start in 90 seconds.
    echo        Open XAMPP Control Panel and check the MySQL error log.
    pause
    exit /b 1
)
:mysql_up
echo        MySQL is running.

REM ---- Step 2: Database ------------------------------------------------------
echo  [2/7] Ensuring database 'vmh_hms' exists...
"%MYSQL%" -u root -e "CREATE DATABASE IF NOT EXISTS vmh_hms CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
if errorlevel 1 (
    echo        ERROR: could not create/access database. Check MySQL root access.
    pause
    exit /b 1
)
echo        Database ready.

REM ---- Step 3: Backend Python env --------------------------------------------
echo  [3/7] Checking backend Python environment...
if not exist "%BACKEND%\.env" (
    echo        Creating backend\.env from .env.example...
    copy "%BACKEND%\.env.example" "%BACKEND%\.env" >nul
)
if not exist "%PY%" (
    echo        Creating virtual environment ^(first run takes a few minutes^)...
    cd /d "%BACKEND%"
    python -m venv .venv
    if errorlevel 1 (
        echo        ERROR: 'python' not found. Install Python 3.11+ and retry.
        pause
        exit /b 1
    )
)
cd /d "%BACKEND%"
"%PY%" -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    echo        Installing backend packages ^(first run takes a few minutes^)...
    "%PY%" -m pip install --quiet --upgrade pip
    if errorlevel 1 goto :pip_failed
    "%PY%" -m pip install --quiet -r requirements.txt
    if errorlevel 1 goto :pip_failed
    "%PY%" -m pip install --quiet email-validator
    if errorlevel 1 goto :pip_failed
)
echo        Backend packages ready.
goto :migrations

:pip_failed
echo        ERROR: pip install failed. Check your internet connection once.
pause
exit /b 1

REM ---- Step 4: Alembic migrations --------------------------------------------
:migrations
echo  [4/7] Applying database migrations...
"%PY%" -m alembic upgrade head
if errorlevel 1 (
    echo        ERROR: Alembic migrations failed. See the messages above.
    echo        Do not delete the database; restore backups\ if needed.
    pause
    exit /b 1
)
echo        Migrations are up to date.

REM ---- Step 5: Demo seed ------------------------------------------------------
echo  [5/7] Seeding demo data ^(safe to re-run^)...
"%PY%" -m app.db.seed.seed
if errorlevel 1 (
    echo        ERROR: demo seed failed. See the messages above.
    pause
    exit /b 1
)
echo        Seed verified: 7 demo accounts.

REM ---- Step 6: Backend --------------------------------------------------------
echo  [6/7] Starting backend API on http://127.0.0.1:8000 ...
curl -s --max-time 3 http://127.0.0.1:8000/health >nul 2>&1
if errorlevel 1 (
    start "VMH Backend :8000" cmd /k "cd /d "%BACKEND%" && "%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
    echo        Waiting for backend to respond...
    for /L %%i in (1,1,30) do (
        timeout /t 2 /nobreak >nul
        curl -s --max-time 3 http://127.0.0.1:8000/health >nul 2>&1
        if not errorlevel 1 goto :backend_up
    )
    echo        ERROR: backend did not answer in 60 seconds.
    echo        Check the 'VMH Backend :8000' window for the traceback.
    pause
    exit /b 1
) else (
    echo        Backend already running.
)
:backend_up
echo        Backend is up: http://127.0.0.1:8000 ^(API docs: /docs^)

REM ---- Step 7: Frontend -------------------------------------------------------
echo  [7/7] Starting frontend on http://127.0.0.1:5174 ...
curl -s --max-time 3 http://127.0.0.1:5174/ >nul 2>&1
if errorlevel 1 (
    if not exist "%FRONTEND%\node_modules" (
        echo        Installing frontend packages ^(first run takes a few minutes^)...
        cd /d "%FRONTEND%"
        call npm install --no-audit --no-fund
        if errorlevel 1 (
            echo        ERROR: npm install failed. Check Node.js and internet access.
            pause
            exit /b 1
        )
    )
    start "VMH Frontend :5174" cmd /k "cd /d "%FRONTEND%" && npm run dev"
    echo        Waiting for frontend...
    for /L %%i in (1,1,30) do (
        timeout /t 2 /nobreak >nul
        curl -s --max-time 3 http://127.0.0.1:5174/ >nul 2>&1
        if not errorlevel 1 goto :frontend_up
    )
    echo        ERROR: frontend did not answer in 60 seconds.
    echo        Check the 'VMH Frontend :5174' window for errors.
    pause
    exit /b 1
) else (
    echo        Frontend already running.
)
:frontend_up
echo        Frontend is up: http://127.0.0.1:5174

echo.
echo  ================================================================
echo   ALL RUNNING! Opening the app in your browser...
echo.
echo   Login page : http://127.0.0.1:5174/login
echo   Ask your administrator for the current demo password.
echo     admin ^| doctor1 ^| doctor2 ^| nurse1 ^| nurse2 ^| patient1 ^| pharma1
echo   Chatbot is rule-based - Ollama is NOT required.
echo   Or register a new patient at: http://127.0.0.1:5174/register
echo  ================================================================
echo.
start "" "http://127.0.0.1:5174/login"
echo  Keep the MySQL, Backend and Frontend windows open while using the app.
echo  To stop, close the 'VMH Backend' and 'VMH Frontend' windows.
echo.
pause
