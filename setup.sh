#!/bin/bash
# One-time setup: creates a virtual environment, installs dependencies,
# and installs the launchd agent for auto-start on login.
# Run from the repo root: bash setup.sh

set -e
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== Search Memory Setup ==="

# Check for .env
if [ ! -f "$REPO_DIR/.env" ]; then
    cp "$REPO_DIR/.env.example" "$REPO_DIR/.env"
    echo ""
    echo "Created .env from template."
    echo "IMPORTANT: Edit .env and set your GEMINI_API_KEY before continuing."
    echo "  open $REPO_DIR/.env"
    echo ""
    exit 1
fi

# Create venv
VENV="$REPO_DIR/.venv"
if [ ! -d "$VENV" ]; then
    echo "▸ Creating virtual environment..."
    python3 -m venv "$VENV"
fi

# Install deps
echo "▸ Installing Python dependencies..."
"$VENV/bin/pip" install --quiet --upgrade pip
"$VENV/bin/pip" install -r "$REPO_DIR/backend/requirements.txt"

# Install launchd agent for auto-start on login
PLIST_DEST="$HOME/Library/LaunchAgents/com.searchmemory.backend.plist"
LOG_DIR="$HOME/.search_memory/logs"
mkdir -p "$LOG_DIR"

echo "▸ Installing launchd auto-start agent..."
cat > "$PLIST_DEST" << PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.searchmemory.backend</string>
  <key>ProgramArguments</key>
  <array>
    <string>$VENV/bin/uvicorn</string>
    <string>main:app</string>
    <string>--host</string><string>127.0.0.1</string>
    <string>--port</string><string>8765</string>
  </array>
  <key>WorkingDirectory</key>
  <string>$REPO_DIR/backend</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>HOME</key><string>$HOME</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key>
  <string>$LOG_DIR/server.log</string>
  <key>StandardErrorPath</key>
  <string>$LOG_DIR/error.log</string>
</dict>
</plist>
PLIST

launchctl unload "$PLIST_DEST" 2>/dev/null || true
launchctl load "$PLIST_DEST"

echo ""
echo "=== Setup complete! ==="
echo ""
echo "Server will auto-start on every login."
echo ""
echo "Controls:"
echo "  Logs  : tail -f ~/.search_memory/logs/server.log"
echo "  Stop  : launchctl unload ~/Library/LaunchAgents/com.searchmemory.backend.plist"
echo "  Start : bash launch.sh"
echo ""
echo "Index existing files:"
echo "  $VENV/bin/python scripts/backfill.py --dirs ~/Downloads --dry-run"
echo ""
echo "Deploy to Google Cloud:"
echo "  bash deploy.sh"
