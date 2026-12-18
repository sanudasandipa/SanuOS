@echo off
cd /d "%~dp0"
python app\home.py
if errorlevel 1 (
  echo Install PyQt6 or PySide6 Essentials for the optional Windows preview.
  pause
)
