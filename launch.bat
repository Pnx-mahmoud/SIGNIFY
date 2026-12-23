@echo off
title Smart ASL Learning Platform
cd /d "%~dp0"

echo ================================================================
echo   Smart ASL Learning Platform
echo ================================================================

where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python was not found in your system PATH!
    echo Please ensure Python 3.10+ is installed and added to PATH.
    echo.
    pause
    exit /b 1
)

python launch_app.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [Launcher] Server exited with code %ERRORLEVEL%.
    pause
)
