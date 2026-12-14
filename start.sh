#!/usr/bin/env bash
set -e
ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "Starting CutScript Backend (http://127.0.0.1:8000)..."
(cd "$ROOT_DIR/backend" && uvicorn app.main:app --reload --port 8000) &
BACK_PID=$!

echo "Starting CutScript Frontend (http://localhost:5173)..."
(cd "$ROOT_DIR/frontend" && npm run dev) &
FRONT_PID=$!

trap "kill $BACK_PID $FRONT_PID 2>/dev/null || true" EXIT
wait
