"""MCP Tool Adapter - Adapts MCP tools to be used by the ADK agent."""

import logging
from typing import Any, Dict, List, Optional, Callable
import asyncio

from .mcp_client import McpClient

logger = logging.getLogger(__name__)


class McpToolDefinition:
    """Represents an MCP tool definition."""
    
    def __init__(self, definition: Dict[str, Any]):
        """Initialize from MCP tool definition.
        
        Args:
            definition: Raw tool definition from MCP server
        """
        self.name: str = definition.get("name", "unknown")
        self.description: str = definition.get("description", "")
        self.input_schema: Dict[str, Any] = definition.get("inputSchema", {})
    
    def get_parameters(self) -> Dict[str, Any]:
        """Get parameter schema for function declaration."""
        properties = self.input_schema.get("properties", {})
        required = self.input_schema.get("required", [])
        
        params = {}
        for name, prop in properties.items():
            param_type = prop.get("type", "string")
            param_desc = prop.get("description", "")
            params[name] = {
                "type": param_type,
                "description": param_desc
            }
        
        return {
            "type": "object",
            "properties": params,
            "required": required
        }


class McpToolAdapter:
    """Adapter that wraps MCP tools for use with ADK agents."""
    
    def __init__(self, mcp_client: McpClient, tool_definition: Dict[str, Any]):
        """Initialize the adapter.
        
        Args:
            mcp_client: MCP client instance
            tool_definition: Tool definition from MCP server
        """
        self.mcp_client = mcp_client
        self.tool_def = McpToolDefinition(tool_definition)
        
    @property
    def name(self) -> str:
        """Get tool name."""
        return self.tool_def.name
    
    @property
    def description(self) -> str:
        """Get tool description."""
        return self.tool_def.description
    
    def get_function_declaration(self) -> Dict[str, Any]:
        """Get function declaration for Gemini API.
        
        Returns:
            Function declaration dictionary
        """
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.tool_def.get_parameters()
        }
    
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the MCP tool.
        
        Args:
            parameters: Tool parameters
            
        Returns:
            Tool execution result
        """
        try:
            logger.info(f"*** Calling MCP tool '{self.name}' with parameters: {parameters}")
            
            result = await self.mcp_client.call_tool(self.name, parameters)
            
            if result is None or "error" in result:
                logger.error(f"MCP server error for tool '{self.name}': {result}")
                return {"error": f"Failed to execute {self.name}"}
            
            logger.info(f"*** MCP tool '{self.name}' returned successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error calling MCP tool '{self.name}': {e}")
            return {"error": str(e)}


async def discover_mcp_tools(mcp_client: McpClient) -> List[McpToolAdapter]:
    """Discover all tools from an MCP server and create adapters.
    
    Args:
        mcp_client: MCP client instance
        
    Returns:
        List of MCP tool adapters
    """
    tools = []
    
    try:
        # Initialize connection
        await mcp_client.initialize()
        
        # List available tools
        tool_definitions = await mcp_client.list_tools()
        
        logger.info(f"*** Discovered {len(tool_definitions)} MCP tools from server")
        
        for tool_def in tool_definitions:
            name = tool_def.get("name", "unknown")
            logger.info(f"*** Creating adapter for MCP tool: {name}")
            tools.append(McpToolAdapter(mcp_client, tool_def))
            
    except Exception as e:
        logger.error(f"Failed to discover MCP tools: {e}")
        raise RuntimeError("MCP tool discovery failed") from e
    
    return tools
