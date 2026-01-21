# MCP Server

A standalone MCP (Model Context Protocol) server for the ADK Root Agent.

## Overview

This server implements the MCP protocol and provides sample tools for the ADK Root Agent.

## Features

- **JSON-RPC 2.0** protocol support
- Sample tools:
  - `searchItems` - Search for items matching a query
  - `getItemDetails` - Get detailed information about an item
  - `createItem` - Create a new item
  - `getWeather` - Get weather information for a location
  - `calculate` - Evaluate mathematical expressions

## Installation

```bash
cd mcp-server
pip install -e .
```

Or install dependencies directly:

```bash
pip install -r requirements.txt
```

## Usage

### Running the server

```bash
# Using the installed command
mcp-server --port 8081

# Or using Python directly
python -m mcp_server --port 8081
```

### Configuration

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `MCP_SERVER_PORT` | `8081` | Port to run the server on |
| `LOG_LEVEL` | `INFO` | Logging level |

## API Endpoints

### MCP JSON-RPC Endpoint
- **POST** `/mcp/http` - MCP protocol endpoint

### Health Check
- **GET** `/` - Server health status

## MCP Methods

| Method | Description |
|--------|-------------|
| `initialize` | Initialize connection with client |
| `tools/list` | List available tools |
| `tools/call` | Execute a tool |

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black src/
isort src/
```

## License

MIT
