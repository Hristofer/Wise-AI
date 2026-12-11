@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Creating Python virtual environment...
    python -m venv .venv
)
call .venv\Scripts\activate.bat
echo Installing or checking required packages...
python -m pip install -r requirements.txt
echo Starting FoodWise AI...
python frontend\app.py
pause
