#!/usr/bin/env bash
# One-time setup: clone the app at the exact commit under test and install the test tooling.
# Run from the repo root (Git Bash on Windows is fine).
set -euo pipefail

COMMIT=62d13ef
if [ ! -d taskflow ]; then
  git clone https://github.com/el-amin-dev/taskflow.git taskflow
fi
git -C taskflow checkout "$COMMIT"
echo "App under test: $(git -C taskflow rev-parse --short HEAD)"

cp -n taskflow/backend/.env.example taskflow/backend/.env || true
cp -n taskflow/frontend/.env.example taskflow/frontend/.env || true
echo "Edit taskflow/backend/.env (JWT_SECRET >= 32 chars) and set VITE_API_URL=http://localhost:8000 in taskflow/frontend/.env"

python3.12 -m venv venv 2>/dev/null || python -m venv venv
# shellcheck disable=SC1091
source venv/bin/activate 2>/dev/null || source venv/Scripts/activate
pip install -r requirements.txt
playwright install chromium firefox webkit
