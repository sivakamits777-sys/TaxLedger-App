@echo off
echo ==========================================================
echo Starting 10xLedger Setup and Server
echo ==========================================================

:: Check if venv exists, if not create it
if not exist "venv\Scripts\activate.bat" (
    echo [INFO] Creating Python virtual environment...
    python -m venv venv
    
    echo [INFO] Installing required dependencies...
    call venv\Scripts\activate.bat
    pip install -r requirements.txt
) else (
:: Activate virtual environment
call venv\Scripts\activate.bat

:: Check for key dependency, install if missing
echo [INFO] Verifying dependencies...
python -c "import fastapi" >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [INFO] One or more dependencies missing. Installing requirements...
    pip install -r requirements.txt
)

:: Run the application
cd tax_ledger_app
echo [INFO] Starting FastAPI application...
python main.py

pause
