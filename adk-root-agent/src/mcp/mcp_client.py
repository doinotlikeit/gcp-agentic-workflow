"""MCP (Model Context Protocol) client implementation."""

import httpx
import logging
from typing import Any, Dict, List, Optional

from ..config import settings

logger = logging.getLogger(__name__)


class McpClient:
    """Client for communicating with MCP servers using JSON-RPC 2.0 protocol."""
    
    def __init__(self, server_url: Optional[str] = None):
        """Initialize MCP client.
        
        Args:
            server_url: MCP server URL. Defaults to settings.mcp_server_url
        """
        self.server_url = server_url or settings.mcp_server_url
        self._request_id = 0
        self._client = httpx.AsyncClient(timeout=30.0)
        logger.info(f"MCP Client initialized with server URL: {self.server_url}")
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()
    
    async def initialize(self) -> Optional[Dict[str, Any]]:
        """Initialize connection with MCP server."""
        return await self._call_method("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "adk-root-agent-python",
                "version": "1.0.0"
            }
        })
    
    async def list_tools(self) -> List[Dict[str, Any]]:
        """List available tools from MCP server."""
        response = await self._call_method("tools/list", {})
        if response and "tools" in response:
            return response["tools"]
        return []
    
    async def call_tool(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Call a tool on the MCP server.
        
        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments
            
        Returns:
            Tool response as a dictionary
        """
        params = {
            "name": tool_name,
            "arguments": arguments or {}
        }
        
        response = await self._call_method("tools/call", params)
        
        if response and "content" in response:
            content = response["content"]
            if content and len(content) > 0:
                first_content = content[0]
                if first_content.get("type") == "text":
                    text = first_content.get("text", "")
                    try:
                        import json
                        return json.loads(text)
                    except Exception as e:
                        logger.warning(f"Failed to parse tool response as JSON: {e}")
                        return {"text": text}
        
        return response or {"error": "No response from MCP server"}
    
    async def _call_method(
        self,
        method: str,
        params: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Call a JSON-RPC method on the MCP server.
        
        Args:
            method: JSON-RPC method name
            params: Method parameters
            
        Returns:
            Result from the RPC call, or None on error
        """
        try:
            self._request_id += 1
            request = {
                "jsonrpc": "2.0",
                "id": self._request_id,
                "method": method,
                "params": params
            }
            
            logger.debug(f"MCP Request: {request}")
            
            response = await self._client.post(
                f"{self.server_url}/mcp/http",
                json=request,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            
            result = response.json()
            logger.debug(f"MCP Response: {result}")
            
            if "error" in result and result["error"]:
                logger.error(f"MCP Error: {result['error']}")
                return None
            
            return result.get("result")
            
        except httpx.ConnectError as e:
            logger.warning(f"Failed to connect to MCP server at {self.server_url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error calling MCP method {method}: {e}")
            return None
    
    def is_available(self) -> bool:
        """Check if MCP server is available (synchronous check not implemented)."""
        # This would need to be async in real usage
        return True
