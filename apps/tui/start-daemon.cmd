@echo off
cd /d C:\alexandria
set PYTHONPATH=C:\alexandria\src
python -m alexandria_harness daemon serve --host 127.0.0.1 --port 8795
