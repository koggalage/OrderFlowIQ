@echo off
echo Starting SMC Signals Application...

REM Start the scheduler service in background
echo Starting signal generation service...
start /B python scheduler_service.py start

REM Wait a moment for service to start
timeout /t 3 /nobreak >nul

REM Start the Streamlit dashboard
echo Starting dashboard...
python -m streamlit run streamlit_app.py

echo SMC Signals stopped.
pause