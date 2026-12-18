@echo off
cd /d "%~dp0"
python app\pulse.py
if errorlevel 1 pause
