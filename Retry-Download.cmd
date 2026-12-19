@echo off
cd /d "%~dp0"
python transfer.py --retry
pause
