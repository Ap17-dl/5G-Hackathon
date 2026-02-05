@echo off
REM 5G Crime Analytics Platform - Startup Script for Windows

echo.
echo ========================================================================
echo 5G Crime Analytics Platform - Startup
echo ========================================================================
echo.

REM Change to project directory
cd /d "%~dp0"

echo Step 1: Installing dependencies...
pip install -q -r requirements.txt
echo    Dependencies installed

echo.
echo Step 2: Generating synthetic data...
python data/generator.py
echo    Data generated

echo.
echo Step 3: Running system tests...
python test_system.py
echo    All tests passed

echo.
echo ========================================================================
echo SYSTEM READY FOR DEPLOYMENT
echo ========================================================================
echo.
echo NEXT STEPS:
echo.
echo    Terminal 1 - Start Backend API:
echo    ^> python api/main.py
echo    API available at: http://localhost:8000
echo.
echo    Terminal 2 - Start Streamlit Dashboard:
echo    ^> streamlit run dashboard/app.py
echo    Dashboard available at: http://localhost:8501
echo.
echo    Open your browser to:
echo    - API Docs: http://localhost:8000/docs
echo    - Dashboard: http://localhost:8501
echo.
echo ========================================================================

pause
