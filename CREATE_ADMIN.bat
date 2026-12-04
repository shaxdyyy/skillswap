@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run START_SKILLSWAP.bat first to finish setup.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" manage.py createsuperuser
pause
