@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher was not found.
  echo Install Python 3.10 or later, then run: py -m pip install -r "Source Code\requirements.txt"
  pause
  exit /b 1
)
py -3 "Source Code\gui.py"
if errorlevel 1 (
  echo.
  echo AirKeys Control Center could not start.
  echo If this is the first run, install dependencies with:
  echo py -m pip install -r "Source Code\requirements.txt"
  pause
  exit /b 1
)
endlocal
