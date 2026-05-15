@echo off
echo ============================================
echo   TailorTalk AI - Local Dev Launcher
echo ============================================

:: Set working dir to script location (project root)
cd /d "%~dp0"

:: Install backend deps if needed
echo.
echo Checking backend dependencies...
cd backend
py -m pip install -r requirements.txt -q
cd ..

:: Install frontend deps if needed
echo Checking frontend dependencies...
cd frontend
py -m pip install streamlit httpx -q
cd ..

echo.
echo [1/2] Starting FastAPI Backend on port 8000...
start "TailorTalk-Backend" cmd /k "cd /d %~dp0backend && py -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

:: Give backend 4 seconds to start
timeout /t 4 /nobreak >nul

echo [2/2] Starting Streamlit Frontend on port 8501...
start "TailorTalk-Frontend" cmd /k "cd /d %~dp0frontend && set BACKEND_URL=http://localhost:8000 && py -m streamlit run app.py --server.port 8501 --server.headless true"

echo.
echo ============================================
echo   Both servers are starting!
echo.
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:8501
echo   API Docs: http://localhost:8000/docs
echo ============================================
echo.
echo NEXT STEPS:
echo   1. Open http://localhost:8501 in your browser
echo   2. Enter your Gemini API key in the Sidebar ^> API Key section
echo   3. Upload service_account.json in the Sidebar ^> Google Drive Credentials
echo   4. Start chatting to find your Drive files!
echo.
pause
