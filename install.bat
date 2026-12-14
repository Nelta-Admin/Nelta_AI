@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
if errorlevel 1 (
  echo.
  echo Installation did not finish. See the message above.
  pause
  exit /b 1
)
echo.
echo Nelta is installed. Open it from the desktop or Start menu.
pause
