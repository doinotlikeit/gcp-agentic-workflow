# A2A Agent

A standalone A2A (Agent-to-Agent) agent for the ADK Root Agent.

## Overview

This agent implements the A2A protocol and provides sample skills for the ADK Root Agent.

## Features

- **JSON-RPC 2.0** protocol support
- **Agent Card Discovery** via `/.well-known/agent.json`
- Sample skills:
  - `analyze-text` - Analyze text for sentiment, topics, and summary
  - `generate-content` - Generate content based on a prompt and style
  - `translate-text` - Translate text between languages
  - `schedule-task` - Schedule a task for a specific date and time
  - `get-recommendations` - Get personalized recommendations

## Installation

```bash
cd a2a-agent
pip install -e .
```

Or install dependencies directly:

```bash
pip install -r requirements.txt
```

## Usage

### Running the agent

```bash
# Using the installed command
a2a-agent --port 8082

# Or using Python directly
python -m a2a_agent --port 8082
```

### Configuration

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `A2A_AGENT_PORT` | `8082` | Port to run the agent on |
| `LOG_LEVEL` | `INFO` | Logging level |

## API Endpoints

### Agent Discovery
- **GET** `/.well-known/agent.json` - Agent card for discovery

### A2A JSON-RPC Endpoint
- **POST** `/a2a` - A2A protocol endpoint

### Health Check
- **GET** `/` - Agent health status

## A2A Methods

| Method | Description |
|--------|-------------|
| `tasks/send` | Send a task to execute a skill |
| `tasks/get` | Get task status |
| `tasks/cancel` | Cancel a task |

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
