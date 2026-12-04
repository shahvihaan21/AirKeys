@echo off
setlocal
"%~dp0AirKeys-ControlCenter.exe"
if errorlevel 1 (
    echo.
    echo AirKeys Control Center could not be started.
    pause
)
