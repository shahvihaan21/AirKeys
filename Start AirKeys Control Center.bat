@echo off
setlocal
cd /d "%~dp0"
set "VENV=%~dp0.venv"
set "PYTHON=%VENV%\Scripts\python.exe"

where py >nul 2>nul
if errorlevel 1 (
  echo Python 3 is required to run AirKeys from source.
  echo Install Python 3.10 or later from https://www.python.org/downloads/windows/
  pause
  exit /b 1
)

if not exist "%PYTHON%" (
  echo [1/3] Creating the AirKeys environment...
  py -3 -m venv "%VENV%"
  if errorlevel 1 goto :failed
)

echo [2/3] Checking AirKeys dependencies...
"%PYTHON%" -c "import webview, pynput, winrt" >nul 2>nul
if errorlevel 1 (
  echo Installing required packages. This may take a few minutes on first launch...
  "%PYTHON%" -m pip install --upgrade pip
  if errorlevel 1 goto :failed
  "%PYTHON%" -m pip install -r "%~dp0Source Code\requirements.txt"
  if errorlevel 1 goto :failed
)

echo [3/3] Launching AirKeys Control Center...
"%PYTHON%" "%~dp0Source Code\gui.py"
if errorlevel 1 goto :failed
endlocal
exit /b 0

:failed
echo.
echo AirKeys could not start. Check the error above.
pause
endlocal
exit /b 1
