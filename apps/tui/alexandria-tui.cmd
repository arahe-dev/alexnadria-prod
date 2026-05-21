@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=C:\alexandria\src"
set "OPENCODE_GO_PROXY_KEY=tZ4Cy0FrUkMIHo9czocoEvjL7ChDVL544o9Zl7QQVDo"
set "ALEXANDRIA_MICRO_API_KEY=tZ4Cy0FrUkMIHo9czocoEvjL7ChDVL544o9Zl7QQVDo"
set "ALEXANDRIA_DAEMON_URL=http://127.0.0.1:8795"
set "ALEXANDRIA_CORE_URL=http://127.0.0.1:8767"

:: Start daemon if not running
python -c "from alexandria_harness.client import HarnessClient; HarnessClient().health()" >nul 2>&1
if errorlevel 1 (
    echo Starting Alexandria daemon...
    start "alexandria-daemon" /B python -m alexandria_harness daemon serve --host 127.0.0.1 --port 8795
    timeout /t 3 /nobreak >nul
)

node src/index.js %*
