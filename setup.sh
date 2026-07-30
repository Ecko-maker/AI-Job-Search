#!/bin/bash
set -e
cd "$(dirname "$0")"
echo "============================================"
echo "  Job Search Assistant - Setup (Mac/Linux)"
echo "============================================"

# Backend
echo "[1/3] Setting up Backend..."
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --quiet --upgrade pip setuptools wheel
pip install --quiet -r requirements.txt
[ ! -f .env ] && cp .env.template .env
cd ..

# Frontend
echo "[2/3] Setting up Frontend..."
cd frontend
npm install
[ ! -f .env.local ] && cp .env.local.template .env.local
cd ..

echo "[3/3] Run supabase/schema.sql in your Supabase SQL editor."
echo ""
echo "============================================"
echo "  Setup complete!"
echo ""
echo "  1. Edit backend/.env       - add API keys"
echo "  2. Edit frontend/.env.local - add keys"
echo "  3. bash run_backend.sh     (Terminal 1)"
echo "  4. bash run_frontend.sh    (Terminal 2)"
echo "  5. Open http://localhost:3000"
echo "============================================"
