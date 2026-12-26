@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Missing virtual environment. See README.md for setup.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m katha %*
if errorlevel 1 pause
