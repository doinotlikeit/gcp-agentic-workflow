"""MCP Server implementation.

This server implements the MCP protocol and provides sample tools
for testing the ADK Root Agent.
"""

import json
import logging
import os
import random
import string
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import uvicorn

# Configure logging
log_level = os.getenv("LOG_LEVEL", "INFO").upper()
logging.basicConfig(
    level=getattr(logging, log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(title="MCP Server", version="1.0.0")


# ============================================================================
# Mock Tool Implementations
# ============================================================================

def search_items(query: str, category: Optional[str] = None, limit: int = 5) -> Dict[str, Any]:
    """Mock search items tool - searches for items matching query."""
    items = [
        {
            "id": f"item-{i}",
            "name": f"Result {i} for '{query}'",
            "category": category or "general",
            "relevance": round(random.uniform(0.7, 1.0), 2),
            "description": f"This is a mock result for your search query '{query}'."
        }
        for i in range(1, limit + 1)
    ]
    return {
        "success": True,
        "query": query,
        "category": category,
        "totalResults": len(items),
        "items": items
    }


def get_item_details(item_id: str) -> Dict[str, Any]:
    """Mock get item details tool."""
    return {
        "success": True,
        "item": {
            "id": item_id,
            "name": f"Item {item_id}",
            "description": f"Detailed description for item {item_id}",
            "created": datetime.now().isoformat(),
            "status": "active",
            "metadata": {
                "views": random.randint(100, 10000),
                "rating": round(random.uniform(3.5, 5.0), 1),
                "tags": ["sample", "mock", "test"]
            }
        }
    }


def create_item(name: str, description: str, category: Optional[str] = None) -> Dict[str, Any]:
    """Mock create item tool."""
    item_id = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return {
        "success": True,
        "message": f"Item '{name}' created successfully!",
        "item": {
            "id": item_id,
            "name": name,
            "description": description,
            "category": category or "general",
            "created": datetime.now().isoformat()
        }
    }


def get_weather(location: str, units: str = "celsius") -> Dict[str, Any]:
    """Mock weather tool."""
    temps = {"celsius": (15, 30), "fahrenheit": (59, 86)}
    temp_range = temps.get(units, temps["celsius"])

    return {
        "success": True,
        "location": location,
        "current": {
            "temperature": random.randint(*temp_range),
            "units": units,
            "condition": random.choice(["sunny", "cloudy", "partly cloudy", "rainy"]),
            "humidity": random.randint(40, 80),
            "wind_speed": random.randint(5, 25)
        },
        "forecast": [
            {
                "day": f"Day {i}",
                "high": random.randint(*temp_range),
                "low": random.randint(temp_range[0] - 10, temp_range[0]),
                "condition": random.choice(["sunny", "cloudy", "rainy"])
            }
            for i in range(1, 4)
        ]
    }


def calculate(expression: str) -> Dict[str, Any]:
    """Mock calculator tool."""
    try:
        # Simple safe eval for basic math
        allowed = set("0123456789+-*/().% ")
        if not all(c in allowed for c in expression):
            return {"success": False, "error": "Invalid characters in expression"}

        result = eval(expression)  # Safe for simple math
        return {
            "success": True,
            "expression": expression,
            "result": result
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


# ============================================================================
# Tool Registry
# ============================================================================

TOOLS = {
    "searchItems": {
        "name": "searchItems",
        "description": "Search for items matching a query. Returns a list of matching items with relevance scores.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query"
                },
                "category": {
                    "type": "string",
                    "description": "Optional category to filter by"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results (default: 5)"
                }
            },
            "required": ["query"]
        },
        "handler": search_items
    },
    "getItemDetails": {
        "name": "getItemDetails",
        "description": "Get detailed information about a specific item by its ID.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "itemId": {
                    "type": "string",
                    "description": "The ID of the item to retrieve"
                }
            },
            "required": ["itemId"]
        },
        "handler": get_item_details
    },
    "createItem": {
        "name": "createItem",
        "description": "Create a new item with the given name and description.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the item"
                },
                "description": {
                    "type": "string",
                    "description": "Description of the item"
                },
                "category": {
                    "type": "string",
                    "description": "Optional category for the item"
                }
            },
            "required": ["name", "description"]
        },
        "handler": create_item
    },
    "getWeather": {
        "name": "getWeather",
        "description": "Get current weather and forecast for a location.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "The location to get weather for (city name)"
                },
                "units": {
                    "type": "string",
                    "description": "Temperature units: celsius or fahrenheit (default: celsius)"
                }
            },
            "required": ["location"]
        },
        "handler": get_weather
    },
    "calculate": {
        "name": "calculate",
        "description": "Evaluate a mathematical expression and return the result.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Mathematical expression to evaluate (e.g., '2 + 2', '10 * 5')"
                }
            },
            "required": ["expression"]
        },
        "handler": calculate
    }
}


# ============================================================================
# MCP Protocol Handler
# ============================================================================

def handle_initialize(params: Dict[str, Any]) -> Dict[str, Any]:
    """Handle initialize request."""
    return {
        "protocolVersion": "2024-11-05",
        "capabilities": {
            "tools": {}
        },
        "serverInfo": {
            "name": "mock-mcp-server",
            "version": "1.0.0"
        }
    }


def handle_tools_list(params: Dict[str, Any]) -> Dict[str, Any]:
    """Handle tools/list request."""
    tools = []
    for tool_name, tool_def in TOOLS.items():
        tools.append({
            "name": tool_def["name"],
            "description": tool_def["description"],
            "inputSchema": tool_def["inputSchema"]
        })
    return {"tools": tools}


def handle_tools_call(params: Dict[str, Any]) -> Dict[str, Any]:
    """Handle tools/call request."""
    tool_name = params.get("name")
    arguments = params.get("arguments", {})

    if tool_name not in TOOLS:
        return {
            "content": [{
                "type": "text",
                "text": json.dumps({"error": f"Unknown tool: {tool_name}"})
            }]
        }

    tool = TOOLS[tool_name]
    handler = tool["handler"]

    try:
        # Map argument names (convert camelCase from tool name to snake_case)
        mapped_args = {}
        for key, value in arguments.items():
            # Convert camelCase to snake_case
            snake_key = ''.join(['_' + c.lower() if c.isupper() else c for c in key]).lstrip('_')
            # Handle specific mappings
            if key == "itemId":
                snake_key = "item_id"
            mapped_args[snake_key] = value

        result = handler(**mapped_args)

        return {
            "content": [{
                "type": "text",
                "text": json.dumps(result)
            }]
        }
    except Exception as e:
        logger.error(f"Error executing tool {tool_name}: {e}")
        return {
            "content": [{
                "type": "text",
                "text": json.dumps({"error": str(e)})
            }]
        }


# Method handlers
METHOD_HANDLERS = {
    "initialize": handle_initialize,
    "tools/list": handle_tools_list,
    "tools/call": handle_tools_call
}


@app.post("/mcp/http")
async def mcp_endpoint(request: Request):
    """MCP JSON-RPC endpoint."""
    try:
        body = await request.json()
        logger.info(f"MCP Request: {body}")

        method = body.get("method")
        params = body.get("params", {})
        req_id = body.get("id")

        if method not in METHOD_HANDLERS:
            return JSONResponse({
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}"
                }
            })

        result = METHOD_HANDLERS[method](params)

        response = {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": result
        }

        logger.info(f"MCP Response: {response}")
        return JSONResponse(response)

    except Exception as e:
        logger.error(f"Error processing MCP request: {e}")
        return JSONResponse({
            "jsonrpc": "2.0",
            "id": None,
            "error": {
                "code": -32603,
                "message": str(e)
            }
        })


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"name": "MCP Server", "status": "running", "tools": len(TOOLS)}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


class McpServer:
    """MCP Server class for programmatic use."""

    def __init__(self, port: int = 8081):
        self.port = port

    def run(self):
        """Run the server."""
        uvicorn.run(app, host="0.0.0.0", port=self.port)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="MCP Server")
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("MCP_SERVER_PORT", "8081")),
        help="Port to run on (default: 8081)"
    )
    args = parser.parse_args()

    logger.info(f"Starting MCP Server on port {args.port}")
    logger.info(f"Available tools: {', '.join(TOOLS.keys())}")

    uvicorn.run(app, host="0.0.0.0", port=args.port)


if __name__ == "__main__":
    main()
