@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Creating the Python virtual environment...
    python -m venv .venv
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -c "import pypdf, markdown_it, bleach" >nul 2>&1
if errorlevel 1 (
    echo Installing the required packages...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto fail
)
echo Starting MAVERICK AI V2...
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo.
echo Setup or startup failed. Check the error above, your Python installation and whether port 8080 is already in use.
pause
exit /b 1
