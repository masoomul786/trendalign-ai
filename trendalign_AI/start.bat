@echo off
title TrendAlign AI — Viral Content Engine
color 0B
echo.
echo  =====================================================
echo    TRENDALIGN AI  --  Viral Content Engine
echo    Four.meme AI Sprint 2026
echo  =====================================================
echo.
python --version >nul 2>&1
if %errorlevel% neq 0 (
  echo  [ERROR] Python not found. Install from https://python.org
  echo  Check "Add Python to PATH" during install!
  pause & exit /b 1
)
for /f "tokens=*" %%i in ('python --version 2^>^&1') do echo  [OK] %%i
if not exist "venv\" (
  echo  [SETUP] Creating virtual environment...
  python -m venv venv
)
call venv\Scripts\activate.bat
echo  [SETUP] Installing dependencies...
pip install -r requirements.txt --quiet --disable-pip-version-check
echo.
echo  =====================================================
echo   IMPORTANT: Start LM Studio first!
echo   1. Open LM Studio
echo   2. Load any model (Qwen, Llama, Mistral...)
echo   3. Click Local Server tab -> Start Server (port 1234)
echo  =====================================================
echo.
echo  [START] Opening http://localhost:5000 ...
timeout /t 2 /nobreak >nul
start "" "http://localhost:5000"
python app.py
pause
