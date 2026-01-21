#!/bin/bash
# Setup script for a2a-agent

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Setting up a2a-agent..."

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install in development mode
echo "Installing package in development mode..."
pip install -e ".[dev]"

echo ""
echo "Setup complete!"
echo ""
echo "To run the agent:"
echo "  source venv/bin/activate"
echo "  a2a-agent --port 8082"
echo ""
echo "Or:"
echo "  python -m a2a_agent --port 8082"
