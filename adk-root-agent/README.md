# ADK Root Agent - Python Implementation

A generic Python implementation of the ADK Root Agent that interfaces with the Angular frontend using the AG-UI protocol.

## Features

- **AG-UI Protocol Support**: Full support for the AG-UI protocol over WebSockets
- **Dynamic MCP Server Discovery**: Automatically discovers and integrates with remote MCP servers
- **Dynamic A2A Agent Discovery**: Discovers and delegates tasks to remote A2A agents
- **A2UI Response Formatting**: Formats responses using A2UI metadata for rich UI rendering
- **Generic Design**: No domain-specific functionality - purely generic agent that can work with any MCP/A2A services
- **Session Management**: Maintains conversation state across WebSocket connections
- **Configurable**: Environment-based configuration for all settings

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Angular Frontend                             │
│                    (AG-UI Protocol)                              │
└────────────────────────────┬────────────────────────────────────┘
                             │ WebSocket
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    ADK Root Agent (Python)                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐   │
│  │   WebSocket  │  │    Agent     │  │   Tool Discovery     │   │
│  │   Handler    │──│   (Gemini)   │──│      Service         │   │
│  └──────────────┘  └──────────────┘  └──────────────────────┘   │
│                                              │                   │
│         ┌────────────────────────────────────┼───────────────┐   │
│         │                                    │               │   │
│         ▼                                    ▼               │   │
│  ┌──────────────┐                    ┌──────────────┐        │   │
│  │  MCP Client  │                    │  A2A Client  │        │   │
│  └──────────────┘                    └──────────────┘        │   │
└─────────┼────────────────────────────────────┼───────────────────┘
          │                                    │
          ▼                                    ▼
┌──────────────────┐                  ┌──────────────────┐
│   MCP Servers    │                  │   A2A Agents     │
│  (Tool Providers)│                  │  (Task Handlers) │
└──────────────────┘                  └──────────────────┘
```

## Quick Start

### 1. Install Dependencies

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .
```

### 2. Configure Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your settings
# Required: GOOGLE_CLOUD_PROJECT, GOOGLE_CLOUD_LOCATION
```

### 3. Run the Agent

```bash
# Run the main application
python -m src.main

# Or using uvicorn directly
uvicorn src.main:app --host 0.0.0.0 --port 8080 --reload
```

### 4. Start MCP Server and A2A Agent

The MCP server and A2A agent are separate projects. Start them in separate terminals:

```bash
# Terminal 1 - MCP Server (port 8081)
cd ../mcp-server
source venv/bin/activate
mcp-server --port 8081

# Terminal 2 - A2A Agent (port 8082)
cd ../a2a-agent
source venv/bin/activate
a2a-agent --port 8082
```

See [mcp-server/README.md](../mcp-server/README.md) and [a2a-agent/README.md](../a2a-agent/README.md) for more details.

## Configuration

Environment variables (can be set in `.env` file):

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_CLOUD_PROJECT` | GCP Project ID | Required |
| `GOOGLE_CLOUD_LOCATION` | GCP Location | `us-central1` |
| `GEMINI_MODEL` | Gemini model name | `gemini-2.0-flash` |
| `SERVER_PORT` | Application port | `8080` |
| `WEBSOCKET_ALLOWED_ORIGINS` | Allowed WebSocket origins | `http://localhost:4200` |
| `MCP_SERVER_URL` | MCP server URL | `http://localhost:8081` |
| `A2A_AGENT_URL` | A2A agent URL | `http://localhost:8082` |
| `A2A_AGENT_ENABLED` | Enable A2A agent | `true` |
| `TOOL_DISCOVERY_POLL_INTERVAL` | Tool discovery poll interval (seconds) | `10` |
| `AGENT_NAME` | Agent name | `GenericRootAgent` |
| `AGENT_DESCRIPTION` | Agent description | `A generic AI assistant` |

## Project Structure

```
adk-root-agent/
├── src/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration management
│   ├── websocket_handler.py    # WebSocket handler for AG-UI
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── adk_agent.py        # Main ADK agent implementation
│   │   └── tool_discovery.py   # Tool discovery service
│   ├── mcp/
│   │   ├── __init__.py
│   │   ├── mcp_client.py       # MCP client implementation
│   │   └── mcp_tool_adapter.py # MCP to ADK tool adapter
│   ├── a2a/
│   │   ├── __init__.py
│   │   ├── a2a_client.py       # A2A client implementation
│   │   └── a2a_tool_adapter.py # A2A to ADK tool adapter
│   ├── models/
│   │   ├── __init__.py
│   │   └── session.py          # Session state models
│   └── utils/
│       ├── __init__.py
│       └── a2ui_builder.py     # A2UI metadata builder
├── pyproject.toml              # Project configuration
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Docker configuration
├── setup.sh                    # Setup script
├── start-agent.sh              # Start script
├── .env.example                # Example environment file
└── README.md                   # This file
```

## Related Projects

- [mcp-server](../mcp-server/) - MCP (Model Context Protocol) server
- [a2a-agent](../a2a-agent/) - A2A (Agent-to-Agent) agent
- [angular-frontend](../angular-frontend/) - Angular frontend

## AG-UI Protocol

The agent communicates with the frontend using the AG-UI (Agent-to-UI) protocol over WebSockets.

### Message Types

**Client to Server:**
```json
{
  "type": "chat",
  "message": {
    "sessionId": "session-uuid",
    "appId": "app-id",
    "userId": "user-id",
    "messageId": "message-uuid",
    "timestamp": "2024-01-20T10:00:00Z",
    "content": "User message text",
    "type": "user"
  }
}
```

**Server to Client:**
```json
{
  "type": "chat",
  "message": {
    "sessionId": "session-uuid",
    "type": "agent",
    "timestamp": "2024-01-20T10:00:01Z",
    "messageId": "message-uuid",
    "content": "",
    "data": {
      "format": "a2ui",
      "components": [...]
    }
  }
}
```

### A2UI Components

The agent formats responses using A2UI components for rich UI rendering:

- `text` - Text content with variants (heading, subheading, body, caption)
- `card` - Card with title, subtitle, and content
- `grid` - Grid layout for items
- `button` - Interactive buttons
- `image` - Images with captions
- `image-gallery` - Image galleries
- `list` - Ordered/unordered lists
- `divider` - Visual separators
- `json` - JSON tree display
- `table` - Tabular data with pagination
- `status` - Status messages with icons

## Development

### Running Tests

```bash
pytest tests/
```

### Code Formatting

```bash
black src/
isort src/
```

### Type Checking

```bash
mypy src/
```

## License

MIT License
