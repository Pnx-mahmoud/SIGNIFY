@echo off
title Signify - ASL Learning and Edge Vision Platform
cd /d "%~dp0"

echo ======================================================================
echo   Signify - Unified Server Launcher
echo ======================================================================
echo.

:: 1. Check for Python executable
python --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_EXE=python"
    goto :RUN_SERVER
)

py --version >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    set "PYTHON_EXE=py"
    goto :RUN_SERVER
)

echo [ERROR] Python was not found in your system PATH!
echo Please install Python 3.10+ from https://www.python.org/downloads/
echo Make sure to check "Add Python to PATH" during installation.
echo.
pause
exit /b 1

:RUN_SERVER
echo [Signify] Starting server via %PYTHON_EXE% launch_server.py ...
echo.
%PYTHON_EXE% launch_server.py %*

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ======================================================================
    echo [ERROR] Signify server stopped with exit code %ERRORLEVEL%.
    echo Check logs/signify.log for detailed stack traces.
    echo ======================================================================
    echo.
    pause
)
