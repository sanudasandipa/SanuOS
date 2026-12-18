@echo off
cd /d "%~dp0"
echo Start your Debian builder VM first. Leave SanuOS-Test off during the build.
python transfer.py
if errorlevel 1 (
  echo Build incomplete. Review the messages above.
  pause
  exit /b 1
)
pause
