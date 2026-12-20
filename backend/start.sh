#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")"

export APP_ENV="${APP_ENV:-production}"
export PYTHONUNBUFFERED=1

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"

if [ -x ".venv/bin/python" ]; then
    PYTHON_BIN=".venv/bin/python"
else
    PYTHON_BIN="python"
fi

echo "=========================================="
echo "DataMind AI Backend v1.0.0"
echo "=========================================="
echo "Environment: ${APP_ENV}"
echo "Host: ${HOST}"
echo "Port: ${PORT}"
echo "Workers: 1"
echo "=========================================="

exec "$PYTHON_BIN" -m uvicorn app.main:app \
    --host "$HOST" \
    --port "$PORT" \
    --workers 1 \
    --timeout-keep-alive 5 \
    --timeout-graceful-shutdown 30