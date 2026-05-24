@echo off
setlocal
set "ALEXANDRIA_ROOT=%~dp0"
set "PYTHONPATH=%ALEXANDRIA_ROOT%src;%PYTHONPATH%"
if exist "%ALEXANDRIA_ROOT%data\alexandria-local-env.cmd" call "%ALEXANDRIA_ROOT%data\alexandria-local-env.cmd"
if not defined ALEXANDRIA_DAEMON_URL set "ALEXANDRIA_DAEMON_URL=http://127.0.0.1:8795"
if not defined ALEXANDRIA_CORE_URL set "ALEXANDRIA_CORE_URL=http://127.0.0.1:8767"

:: Check for --plain flag
echo %* | findstr /c:"--plain" >nul 2>&1
if not errorlevel 1 (
    python -m alexandria_harness %*
    exit /b %errorlevel%
)

:: Scriptable commands go to Python
if not "%~1"=="" (
    if /i "%~1"=="harness" goto :python
    if /i "%~1"=="workspace" goto :python
    if /i "%~1"=="integration" goto :python
    if /i "%~1"=="briefing" goto :python
    if /i "%~1"=="chat" goto :python
    if /i "%~1"=="feedback" goto :python
    if /i "%~1"=="proof" goto :python
    if /i "%~1"=="handoff" goto :python
    if /i "%~1"=="schedule" goto :python
    if /i "%~1"=="run" goto :python
    if /i "%~1"=="approval" goto :python
    if /i "%~1"=="chatgpt" goto :python
    if /i "%~1"=="audit" goto :python
    if /i "%~1"=="artifact" goto :python
    if /i "%~1"=="setup" goto :python
    if /i "%~1"=="status" goto :python
    if /i "%~1"=="tui" goto :tui
)

:tui
:: Kill any existing daemon and start fresh with the API key
python -c "from alexandria_harness.client import HarnessClient; HarnessClient().shutdown()" >nul 2>&1
timeout /t 1 /nobreak >nul

echo Starting Alexandria...
set "PYTHONPATH=%ALEXANDRIA_ROOT%src;%PYTHONPATH%"
start "alexandria-daemon" /B python -m alexandria_harness daemon serve --host 127.0.0.1 --port 8795
timeout /t 3 /nobreak >nul

:: Verify daemon started
python -c "from alexandria_harness.client import HarnessClient; h = HarnessClient().health(); exit(0 if h.get('ok') else 1)" >nul 2>&1
if errorlevel 1 (
    echo Daemon failed to start.
    exit /b 1
)

node "%~dp0apps\tui\src\index.js" %*
exit /b %errorlevel%

:python
python -m alexandria_harness %*
exit /b %errorlevel%
