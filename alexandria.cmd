@echo off
setlocal
set "ALEXANDRIA_ROOT=%~dp0"
set "PYTHONPATH=%ALEXANDRIA_ROOT%src;%PYTHONPATH%"
set "OPENCODE_GO_PROXY_KEY=tZ4Cy0FrUkMIHo9czocoEvjL7ChDVL544o9Zl7QQVDo"
set "ALEXANDRIA_MICRO_API_KEY=tZ4Cy0FrUkMIHo9czocoEvjL7ChDVL544o9Zl7QQVDo"
set "ALEXANDRIA_DAEMON_URL=http://127.0.0.1:8795"
set "ALEXANDRIA_CORE_URL=http://127.0.0.1:8767"

:: Check for --plain flag to use old Python TUI
echo %* | findstr /c:"--plain" >nul 2>&1
if not errorlevel 1 (
    python -m alexandria_harness %*
    exit /b %errorlevel%
)

:: Scriptable commands go to Python daemon
if not "%~1"=="" (
    if /i "%~1"=="harness" goto :python
    if /i "%~1"=="workspace" goto :python
    if /i "%~1"=="integration" goto :python
    if /i "%~1"=="briefing" goto :python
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
:: Start daemon if not running
python -c "from alexandria_harness.client import HarnessClient; HarnessClient().health()" >nul 2>&1
if errorlevel 1 (
    echo Starting Alexandria daemon...
    start "alexandria-daemon" /B python -m alexandria_harness daemon serve --host 127.0.0.1 --port 8795
    timeout /t 3 /nobreak >nul
)
node "%~dp0apps\tui\src\index.js" %*
exit /b %errorlevel%

:python
python -m alexandria_harness %*
exit /b %errorlevel%
