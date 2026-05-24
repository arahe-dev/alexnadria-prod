@echo off
setlocal
cd /d "%~dp0"
set "ALEXANDRIA_ROOT=%~dp0..\.."
for %%I in ("%ALEXANDRIA_ROOT%") do set "ALEXANDRIA_ROOT=%%~fI"
set "PYTHONPATH=%ALEXANDRIA_ROOT%\src"
if exist "%ALEXANDRIA_ROOT%\data\alexandria-local-env.cmd" call "%ALEXANDRIA_ROOT%\data\alexandria-local-env.cmd"
if not defined ALEXANDRIA_DAEMON_URL set "ALEXANDRIA_DAEMON_URL=http://127.0.0.1:8795"
if not defined ALEXANDRIA_CORE_URL set "ALEXANDRIA_CORE_URL=http://127.0.0.1:8767"

:: Start daemon if not running
python -c "from alexandria_harness.client import HarnessClient; HarnessClient().health()" >nul 2>&1
if errorlevel 1 (
    echo Starting Alexandria daemon...
    start "alexandria-daemon" /B python -m alexandria_harness daemon serve --host 127.0.0.1 --port 8795
    timeout /t 3 /nobreak >nul
)

node src/index.js %*
