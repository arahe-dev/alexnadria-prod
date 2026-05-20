@echo off
setlocal
set "ALEXANDRIA_ROOT=%~dp0"
set "PYTHONPATH=%ALEXANDRIA_ROOT%src;%PYTHONPATH%"
python -m alexandria_harness %*
