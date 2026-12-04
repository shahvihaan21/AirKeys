@echo off
setlocal
if not exist "%~dp0ControlCenter\AirKeys-ControlCenter.exe" (
    echo AirKeys Control Center is missing. Reinstall or rebuild the complete AirKeys package.
    pause
    exit /b 1
)
start "" "%~dp0ControlCenter\AirKeys-ControlCenter.exe"
