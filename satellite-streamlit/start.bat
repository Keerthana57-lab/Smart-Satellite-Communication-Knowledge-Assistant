@echo off
title Smart Satellite Communication Assistant
color 0B
echo.
echo  ============================================================
echo   Smart Satellite Communication Knowledge Assistant
echo   Powered by IBM watsonx.ai
echo  ============================================================
echo.

cd /d "%~dp0"

echo [1/2] Starting Flask API server on http://localhost:5000 ...
start "Flask API" cmd /k "py -3.12 flask_api.py"

timeout /t 3 /nobreak >nul

echo [2/2] Starting Streamlit app on http://localhost:8501 ...
echo.
echo  Open your browser at: http://localhost:8501
echo.
start "" "http://localhost:8501"
py -3.12 -m streamlit run app.py --server.port 8501 --server.headless false --theme.base dark

pause
