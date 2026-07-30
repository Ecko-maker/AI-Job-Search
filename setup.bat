@echo off
cd /d "%~dp0"
echo.
echo ============================================
echo   Job Search Assistant - Setup (Windows)
echo ============================================
echo.

echo [1/3] Setting up Backend...
cd backend
python --version >nul 2>&1 || (echo ERROR: Python not found. Install from python.org && pause && exit /b 1)
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel --quiet
.venv\Scripts\python.exe -m pip install -r requirements.txt --prefer-binary
if not exist ".env" copy .env.template .env
cd ..

echo [2/3] Setting up Frontend...
cd frontend
where node >nul 2>&1 || (echo ERROR: Node.js not found. Install from nodejs.org && pause && exit /b 1)
npm install
if not exist ".env.local" copy .env.local.template .env.local
cd ..

echo [3/3] Database setup...
echo    Run supabase\schema.sql in your Supabase SQL editor.
echo    Get free database at https://supabase.com

echo.
echo ============================================
echo   Setup complete!
echo.
echo   Next steps:
echo   1. Edit backend\.env  - add your API keys
echo   2. Edit frontend\.env.local - add your keys
echo   3. Run setup_db.bat   - setup Supabase schema
echo   4. Double-click run_backend.bat
echo   5. Double-click run_frontend.bat
echo   6. Open http://localhost:3000
echo ============================================
pause
