@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0server.py" (
  echo.
  echo server.py was not found. Extract the full Nelta folder first.
  pause
  exit /b 2
)
set "PYTHON_EXE="
set "PYTHON_ARGS="
for /d %%D in ("%ProgramFiles%\WindowsApps\OpenAI.CodexPrimaryRuntime.*") do (
  if not defined PYTHON_EXE if exist "%%~fD\dependencies\python\python.exe" (
    "%%~fD\dependencies\python\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
    if not errorlevel 1 set "PYTHON_EXE=%%~fD\dependencies\python\python.exe"
  )
)
if not defined PYTHON_EXE (
  py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
  if not errorlevel 1 (
    set "PYTHON_EXE=py"
    set "PYTHON_ARGS=-3"
  )
)
if not defined PYTHON_EXE (
  python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>nul
  if not errorlevel 1 set "PYTHON_EXE=python"
)
if not defined PYTHON_EXE (
  echo.
  echo Python 3.9+ was not found. Install Python 3 to run Nelta.
  pause
  exit /b 9009
)
if defined PYTHON_ARGS (
  "%PYTHON_EXE%" %PYTHON_ARGS% "%~dp0server.py" %*
) else (
  "%PYTHON_EXE%" "%~dp0server.py" %*
)
set "APP_EXIT=%ERRORLEVEL%"
if not "%APP_EXIT%"=="0" (
  echo.
  echo Nelta exited with code %APP_EXIT%. Check the error message above.
  pause
)
exit /b %APP_EXIT%
