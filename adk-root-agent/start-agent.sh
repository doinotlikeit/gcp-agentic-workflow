#!/bin/bash
# Start the ADK Root Agent

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Activate virtual environment
source venv/bin/activate

echo "Starting ADK Root Agent on port 8080..."
echo "WebSocket endpoint: ws://localhost:8080/ws"
echo ""

python -m src.main
