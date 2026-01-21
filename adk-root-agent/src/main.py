"""Main FastAPI application for ADK Root Agent."""

import asyncio
import logging
import signal
import sys
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from .config import settings
from .agent import ADKAgent, ToolDiscoveryService
from .websocket_handler import WebSocketHandler

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global instances
tool_discovery: ToolDiscoveryService
agent: ADKAgent
ws_handler: WebSocketHandler


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan manager."""
    global tool_discovery, agent, ws_handler
    
    logger.info("*** Starting ADK Root Agent ***")
    logger.info(f"*** Agent Name: {settings.agent_name}")
    logger.info(f"*** Gemini Model: {settings.gemini_model}")
    logger.info(f"*** MCP Server: {settings.mcp_server_url}")
    logger.info(f"*** A2A Agent: {settings.a2a_agent_url} (enabled: {settings.a2a_agent_enabled})")
    
    # Initialize tool discovery service
    tool_discovery = ToolDiscoveryService()
    await tool_discovery.start()
    
    # Initialize ADK agent
    agent = ADKAgent(tool_discovery)
    
    # Initialize WebSocket handler
    ws_handler = WebSocketHandler(agent)
    
    logger.info("*** ADK Root Agent started successfully ***")
    
    yield
    
    # Shutdown
    logger.info("*** Shutting down ADK Root Agent ***")
    await ws_handler.close_all_connections()
    await tool_discovery.stop()
    logger.info("*** ADK Root Agent shutdown complete ***")


# Create FastAPI application
app = FastAPI(
    title="ADK Root Agent",
    description="Generic Python ADK Root Agent with AG-UI protocol support",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint - health check."""
    return {
        "name": settings.agent_name,
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "agent": settings.agent_name,
        "tools": {
            "mcp_available": tool_discovery.is_mcp_available(),
            "a2a_available": tool_discovery.is_a2a_available(),
            "total_tools": len(tool_discovery.get_all_tools())
        }
    }


@app.get("/tools")
async def list_tools():
    """List all discovered tools."""
    tools = tool_discovery.get_all_tools()
    return {
        "count": len(tools),
        "tools": [
            {
                "name": tool.name,
                "description": tool.description,
                "type": "mcp" if hasattr(tool, 'mcp_client') else "a2a"
            }
            for tool in tools
        ]
    }


async def _handle_websocket(websocket: WebSocket, endpoint_path: str = "unknown"):
    """Common WebSocket handler for AG-UI protocol communication."""
    client_info = f"{websocket.client.host}:{websocket.client.port}" if websocket.client else "unknown"
    logger.info(f"\n{'='*60}")
    logger.info(f"🚀 [WS] New WebSocket connection attempt")
    logger.info(f"   ├─ Endpoint: {endpoint_path}")
    logger.info(f"   └─ Client: {client_info}")
    logger.info(f"{'='*60}")
    
    connection_id = await ws_handler.connect(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
            logger.debug(f"📩 [WS] Data received on {endpoint_path}, length: {len(data)} bytes")
            await ws_handler.handle_message(websocket, connection_id, data)
    except WebSocketDisconnect:
        logger.info(f"👋 [WS] Client disconnected gracefully")
        logger.info(f"   ├─ Connection ID: {connection_id}")
        logger.info(f"   └─ Endpoint: {endpoint_path}")
    except Exception as e:
        logger.error(f"❌ [WS] WebSocket error on {endpoint_path}: {e}")
    finally:
        await ws_handler.disconnect(connection_id)


@app.websocket("/ws")
async def websocket_endpoint_ws(websocket: WebSocket):
    """WebSocket endpoint at /ws path."""
    await _handle_websocket(websocket, "/ws")


@app.websocket("/agent")
async def websocket_endpoint_agent(websocket: WebSocket):
    """WebSocket endpoint at /agent path (for Angular frontend compatibility)."""
    await _handle_websocket(websocket, "/agent")


def main():
    """Main entry point for running the application."""
    import uvicorn
    
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=settings.server_port,
        reload=True,
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    main()
