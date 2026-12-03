@echo off
REM ============================================================================
REM  Vighnaharta HMS - BACKUP
REM  Creates a mysqldump of the database + a zip of the storage/uploads folder.
REM
REM  Usage:  scripts\backup.bat
REM  Output: backups\vmh_hms_<YYYYMMDD-HHMMSS>.sql
REM           backups\storage_<YYYYMMDD-HHMMSS>.zip
REM
REM  RESTORE (see docs/OPERATIONS.md):
REM    1. mysql -u root vmh_hms < backups\vmh_hms_<stamp>.sql
REM    2. Expand-Archive backups\storage_<stamp>.zip -DestinationPath storage\uploads
REM ============================================================================
setlocal
title VMH HMS - Backup

cd /d "%~dp0\.."

REM The real work lives in scripts\backup.py so that the Windows and Unix
REM entry points share exactly the same logic (and the same .env parsing).
if exist "%~dp0..\backend\.venv\Scripts\python.exe" (
    "%~dp0..\backend\.venv\Scripts\python.exe" "%~dp0backup.py" %*
) else (
    python "%~dp0backup.py" %*
)

if errorlevel 1 (
    echo.
    echo  Backup FAILED.
    pause
    exit /b 1
)

echo.
pause
exit /b 0
