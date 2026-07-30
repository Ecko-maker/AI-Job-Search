@echo off
cd /d "%~dp0\backend"
echo Starting backend...
.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
pause
