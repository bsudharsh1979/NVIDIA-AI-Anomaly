#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$ROOT/services/api:$ROOT/services/twin-engine"
export DATABASE_URL="${DATABASE_URL:-sqlite:///$ROOT/data/academy.db}"
mkdir -p "$ROOT/data"
cd "$ROOT/services/api"
python3 -m uvicorn app.main:app --reload --port 8000 --host 127.0.0.1 &
API_PID=$!
cd "$ROOT/apps/web"
npm run dev -- --port 3000 &
WEB_PID=$!
trap 'kill $API_PID $WEB_PID 2>/dev/null || true' EXIT
wait
