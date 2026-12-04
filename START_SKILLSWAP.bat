@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Install Python 3.12, 3.13, or 3.14 from https://www.python.org/downloads/
  echo Select "Add Python to PATH" during installation. Then run this file again.
  pause
  exit /b 1
)
python launcher.py
if errorlevel 1 pause
