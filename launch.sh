#!/bin/bash
# Start the Search Memory backend server.
# Always run from the repo root: bash launch.sh

set -e
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$REPO_DIR/.venv"

# Check .env exists
if [ ! -f "$REPO_DIR/.env" ]; then
    echo "ERROR: .env not found. Run setup.sh first."
    exit 1
fi

# Fall back to system Python if no venv (e.g. after manual pip install)
if [ -f "$VENV/bin/python" ]; then
    PYTHON="$VENV/bin/python"
    UVICORN="$VENV/bin/uvicorn"
else
    echo "No .venv found — using system Python (run setup.sh for an isolated environment)"
    PYTHON="python"
    UVICORN="python -m uvicorn"
fi

echo "Starting Search Memory backend..."
cd "$REPO_DIR/backend"

exec $UVICORN main:app \
    --host 127.0.0.1 \
    --port 8765 \
    --reload
