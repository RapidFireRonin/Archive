@echo off
REM Visual Scheduler Startup Script for Windows
REM This script will start the Visual Scheduler application

echo.
echo ========================================
echo   Visual Scheduler - AI Calendar App
echo ========================================
echo.

REM Check if UV is available
uv --version >nul 2>&1
if %errorlevel% == 0 (
    echo Using UV to run the application...
    uv run python run.py
) else (
    echo UV not found, using Python directly...
    python run.py
)

if %errorlevel% neq 0 (
    echo.
    echo Error: Failed to start the application.
    echo Please check that dependencies are installed:
    echo   uv sync
    echo   OR
    echo   pip install -r requirements.txt
    echo.
    pause
)