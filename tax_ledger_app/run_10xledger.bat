@echo off
echo Starting 10xLedger Backend API...
call "D:\Dynamic_recommendation_ledger\venv\Scripts\activate.bat"
cd /d "D:\Dynamic_recommendation_ledger\tax_ledger_app"
python main.py
pause
