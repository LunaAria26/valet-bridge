@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Gemini Connector Bridge
cd /d "%~dp0"

if not exist "%~dp0logs" mkdir "%~dp0logs" >nul 2>nul
set "LOGFILE=%~dp0logs\start.log"

REM Dedicated ports: 17613/17614 belong to a separate Claude bridge - do not bind them.
set "ZS_BRIDGE_PORT=18613"
set "ZS_BRIDGE_STREAM_PORT=18614"
set "ZS_BRIDGE_ALLOWED_EXTENSION_IDS=cknadhaknjackbgcchphbdgommjofich"
set "ZS_WORKSPACE=%~dp0"

REM Free ONLY our bridge port if a previous instance is still listening.
set "OLDPID="
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :18613 ^| findstr LISTENING 2^>nul') do (
    set "OLDPID=%%a"
)
if defined OLDPID (
    echo   Replacing previous Gemini Connector bridge ^(pid !OLDPID!^) on port 18613...
    taskkill /F /T /PID !OLDPID! >nul 2>nul
    timeout /t 1 /nobreak >nul
)

echo.
echo   +------------------------------------------------------+
echo   ^| Gemini Connector bridge is running.                  ^|
echo   ^| Keep this window open while you use the agent.       ^|
echo   ^| Bridge: ws://127.0.0.1:18613  Live: http://127.0.0.1:18614/ ^|
echo   +------------------------------------------------------+
echo.

if exist "%~dp0bridge.exe" (
    "%~dp0bridge.exe"
) else (
    py -3 "%~dp0bridge.py"
)
set "BRIDGE_EXIT=%errorlevel%"

echo.
if not "%BRIDGE_EXIT%"=="0" (
    echo   Bridge stopped with ERROR code %BRIDGE_EXIT%.
) else (
    echo   Bridge stopped normally.
)
echo   Press any key to close.
pause >nul
exit /b 0
