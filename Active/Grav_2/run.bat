@echo off
echo Starting OmniAgent...

:: Start Backend
start "OmniAgent Backend" cmd /k "cd backend && venv\Scripts\activate && uvicorn main:app --reload --port 8000"

:: Start Frontend Server
start "OmniAgent Frontend" cmd /k "cd frontend && python -m http.server 3000"

:: Open Browser
timeout /t 2 >nul
start http://localhost:3000

echo.
echo OmniAgent is running!
echo Backend: http://localhost:8000
echo Frontend: http://localhost:3000
echo.
pause
