@echo off
echo ============================================================
echo API Security Tester - Web Interface
echo ============================================================
echo.
echo Checking Python installation...
python --version
if %errorlevel% neq 0 (
    echo ERROR: Python not found! Please install Python 3.8 or higher.
    pause
    exit /b 1
)

echo.
echo Checking dependencies...
pip show flask >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing dependencies...
    pip install -r requirements.txt
)

echo.
echo Starting web server...
echo.
echo ============================================================
echo Web interface will be available at:
echo http://127.0.0.1:5000
echo ============================================================
echo.
echo Press Ctrl+C to stop the server
echo.

python web_app.py

pause
