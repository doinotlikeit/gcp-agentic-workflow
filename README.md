# GCP Agentic Workflow

A complete agentic workflow system with an ADK Root Agent, MCP server, A2A agent, and Angular frontend.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Angular Frontend                             │
│                    (AG-UI Protocol)                              │
│                    http://localhost:4200                         │
└────────────────────────────┬────────────────────────────────────┘
                             │ WebSocket
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ADK Root Agent (Python)                       │
│                    http://localhost:8080                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │   WebSocket  │  │    Agent     │  │   Tool Discovery     │   │
│  │   Handler    │──│   (Gemini)   │──│      Service         │   │
│  └──────────────┘  └──────────────┘  └──────────────────────┘   │
└─────────┬────────────────────────────────────┬───────────────────┘
          │                                    │
          ▼                                    ▼
┌──────────────────┐                  ┌──────────────────┐
│   MCP Server     │                  │    A2A Agent     │
│  http://localhost│                  │  http://localhost│
│      :8081       │                  │      :8082       │
└──────────────────┘                  └──────────────────┘
```

## Components

| Component | Port | Description |
|-----------|------|-------------|
| [angular-frontend](angular-frontend/) | 4200 | Angular frontend with AG-UI protocol |
| [adk-root-agent](adk-root-agent/) | 8080 | Main orchestrator agent using Gemini |
| [mcp-server](mcp-server/) | 8081 | MCP (Model Context Protocol) server |
| [a2a-agent](a2a-agent/) | 8082 | A2A (Agent-to-Agent) agent |

## Prerequisites

- Python 3.10+
- Node.js 18+
- Google Cloud Project with Vertex AI enabled
- `gcloud` CLI authenticated

## Quick Start

### 1. Clone and Setup Environment

```bash
# Copy environment file
cp .env.example .env

# Edit .env with your Google Cloud settings
# Required: GOOGLE_CLOUD_PROJECT
```

### 2. Setup All Components

```bash
# Setup MCP Server
cd mcp-server && ./setup.sh && cd ..

# Setup A2A Agent  
cd a2a-agent && ./setup.sh && cd ..

# Setup ADK Root Agent
cd adk-root-agent && ./setup.sh && cd ..

# Setup Angular Frontend
cd angular-frontend && npm install && cd ..
```

### 3. Start All Components

Open 4 terminals and run each component:

**Terminal 1 - MCP Server (port 8081)**
```bash
cd mcp-server
source venv/bin/activate
mcp-server --port 8081
```

**Terminal 2 - A2A Agent (port 8082)**
```bash
cd a2a-agent
source venv/bin/activate
a2a-agent --port 8082
```

**Terminal 3 - ADK Root Agent (port 8080)**
```bash
cd adk-root-agent
source venv/bin/activate
python -m src.main
```

**Terminal 4 - Angular Frontend (port 4200)**
```bash
cd angular-frontend
npm start
```

### 4. Access the Application

Open your browser to: **http://localhost:4200**

## Configuration

### Environment Variables

Create a `.env` file in the root directory:

```bash
# Google Cloud Configuration (Required)
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1

# Gemini Model Configuration
GEMINI_MODEL=gemini-2.0-flash
GEMINI_TEMPERATURE=0.7
GEMINI_MAX_TOKENS=2048

# Server Ports
SERVER_PORT=8080
MCP_SERVER_URL=http://localhost:8081
A2A_AGENT_URL=http://localhost:8082
A2A_AGENT_ENABLED=true

# WebSocket Configuration
WEBSOCKET_ALLOWED_ORIGINS=http://localhost:4200

# Logging
LOG_LEVEL=INFO
```

## Development

### Running Individual Components

#### MCP Server
```bash
cd mcp-server
source venv/bin/activate
mcp-server --port 8081

# Or with Python module
python -m mcp_server --port 8081
```

#### A2A Agent
```bash
cd a2a-agent
source venv/bin/activate
a2a-agent --port 8082

# Or with Python module
python -m a2a_agent --port 8082
```

#### ADK Root Agent
```bash
cd adk-root-agent
source venv/bin/activate
python -m src.main

# Or with uvicorn (with auto-reload)
uvicorn src.main:app --host 0.0.0.0 --port 8080 --reload
```

#### Angular Frontend
```bash
cd angular-frontend
npm start

# Or for production build
npm run build
```

### Docker Support

Each component has a Dockerfile for containerized deployment:

```bash
# Build images
docker build -t mcp-server ./mcp-server
docker build -t a2a-agent ./a2a-agent
docker build -t adk-root-agent ./adk-root-agent
docker build -t angular-frontend ./angular-frontend

# Run containers
docker run -p 8081:8081 mcp-server
docker run -p 8082:8082 a2a-agent
docker run -p 8080:8080 --env-file .env adk-root-agent
docker run -p 4200:80 angular-frontend
```

## Project Structure

```
gcp-agentic-workflow/
├── .env.example              # Example environment configuration
├── .gitignore
├── README.md                 # This file
│
├── adk-root-agent/           # Main orchestrator agent
│   ├── src/
│   │   ├── main.py           # FastAPI application
│   │   ├── config.py         # Configuration
│   │   ├── websocket_handler.py
│   │   ├── agent/            # Agent implementation
│   │   ├── mcp/              # MCP client
│   │   ├── a2a/              # A2A client
│   │   └── utils/            # Utilities
│   ├── pyproject.toml
│   ├── Dockerfile
│   └── README.md
│
├── mcp-server/               # MCP protocol server
│   ├── src/mcp_server/
│   │   ├── server.py         # Server implementation
│   │   └── __main__.py
│   ├── pyproject.toml
│   ├── Dockerfile
│   └── README.md
│
├── a2a-agent/                # A2A protocol agent
│   ├── src/a2a_agent/
│   │   ├── agent.py          # Agent implementation
│   │   └── __main__.py
│   ├── pyproject.toml
│   ├── Dockerfile
│   └── README.md
│
└── angular-frontend/         # Angular UI
    ├── src/
    │   ├── app/
    │   │   ├── components/   # UI components
    │   │   └── services/     # Services
    │   └── environments/
    ├── angular.json
    ├── package.json
    ├── Dockerfile
    └── README.md
```

## Available Tools & Skills

### MCP Server Tools
- `searchItems` - Search for items matching a query
- `getItemDetails` - Get detailed information about an item
- `createItem` - Create a new item
- `getWeather` - Get weather information
- `calculate` - Evaluate mathematical expressions

### A2A Agent Skills
- `analyze-text` - Analyze text for sentiment, topics, and summary
- `generate-content` - Generate content based on a prompt
- `translate-text` - Translate text between languages
- `schedule-task` - Schedule a task
- `get-recommendations` - Get personalized recommendations

## Troubleshooting

### Common Issues

1. **WebSocket connection failed**
   - Ensure all services are running
   - Check CORS settings in `WEBSOCKET_ALLOWED_ORIGINS`

2. **Tool discovery failed**
   - Verify MCP server is running on port 8081
   - Verify A2A agent is running on port 8082

3. **Gemini API errors**
   - Check `GOOGLE_CLOUD_PROJECT` is set correctly
   - Ensure you're authenticated with `gcloud auth application-default login`

4. **Port already in use**
   - Kill existing processes: `lsof -ti:8080 | xargs kill`

## License

MIT
