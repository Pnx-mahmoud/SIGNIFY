@echo off
title Stop Smart ASL Server
cd /d "%~dp0"

echo ================================================================
echo   Stopping Smart ASL Learning Platform Server (Port 8000)...
echo ================================================================

set FOUND=0
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000 ^| findstr LISTENING') do (
    set FOUND=1
    echo Terminating server process PID %%a...
    taskkill /PID %%a /F >nul 2>nul
)

if "%FOUND%"=="0" (
    echo No active server found on port 8000.
) else (
    echo Server stopped successfully!
)

echo.
ping 127.0.0.1 -n 3 >nul
