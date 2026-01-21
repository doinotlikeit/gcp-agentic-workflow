#!/bin/bash
# Start script for ADK Root Agent with mock services

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   ADK Root Agent - Development Setup   ${NC}"
echo -e "${BLUE}========================================${NC}"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}Creating virtual environment...${NC}"
    python3 -m venv venv
fi

# Activate virtual environment
echo -e "${YELLOW}Activating virtual environment...${NC}"
source venv/bin/activate

# Install dependencies
echo -e "${YELLOW}Installing dependencies...${NC}"
pip install -q -r requirements.txt

# Check for .env file
if [ ! -f ".env" ]; then
    echo -e "${YELLOW}Creating .env file from example...${NC}"
    cp .env.example .env
    echo -e "${RED}Please edit .env file with your Google Cloud credentials before running.${NC}"
    echo -e "${RED}Required: GOOGLE_CLOUD_PROJECT${NC}"
fi

echo ""
echo -e "${GREEN}Setup complete!${NC}"
echo ""
echo -e "${BLUE}To start the services, run the following commands in separate terminals:${NC}"
echo ""
echo -e "  ${YELLOW}1. Start Mock MCP Server (port 8081):${NC}"
echo -e "     cd $SCRIPT_DIR && source venv/bin/activate && python -m src.mocks.mock_mcp_server"
echo ""
echo -e "  ${YELLOW}2. Start Mock A2A Agent (port 8082):${NC}"
echo -e "     cd $SCRIPT_DIR && source venv/bin/activate && python -m src.mocks.mock_a2a_agent"
echo ""
echo -e "  ${YELLOW}3. Start ADK Root Agent (port 8080):${NC}"
echo -e "     cd $SCRIPT_DIR && source venv/bin/activate && python -m src.main"
echo ""
echo -e "${BLUE}Or use the helper scripts:${NC}"
echo -e "  ./start-mocks.sh    - Start mock services"
echo -e "  ./start-agent.sh    - Start the main agent"
echo ""
