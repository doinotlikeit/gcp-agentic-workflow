"""Tool discovery service for dynamic tool/skill registration."""

import asyncio
import logging
from typing import Any, Callable, Dict, List, Optional, Union
from dataclasses import dataclass, field
import threading

from ..config import settings
from ..mcp import McpClient, McpToolAdapter, discover_mcp_tools
from ..a2a import A2AClient, A2AToolAdapter, discover_a2a_skills

logger = logging.getLogger(__name__)


@dataclass
class ToolDiscoveryState:
    """State tracking for tool discovery."""
    mcp_discovered: bool = False
    a2a_discovered: bool = False
    mcp_error: Optional[str] = None
    a2a_error: Optional[str] = None


ToolAdapter = Union[McpToolAdapter, A2AToolAdapter]
ToolDiscoveryListener = Callable[[str, List[ToolAdapter]], None]


class ToolDiscoveryService:
    """Service responsible for discovering and managing tools from MCP servers and A2A agents."""
    
    def __init__(self):
        """Initialize the tool discovery service."""
        self._mcp_client: Optional[McpClient] = None
        self._a2a_client: Optional[A2AClient] = None
        
        self._mcp_tools: List[McpToolAdapter] = []
        self._a2a_tools: List[A2AToolAdapter] = []
        
        self._state = ToolDiscoveryState()
        self._listeners: List[ToolDiscoveryListener] = []
        self._lock = threading.Lock()
        
        self._discovery_task: Optional[asyncio.Task] = None
        self._running = False
        
        logger.info(
            f"*** Tool Discovery Service initialized - "
            f"poll interval: {settings.tool_discovery_poll_interval}s, "
            f"A2A enabled: {settings.a2a_agent_enabled}"
        )
    
    async def start(self) -> None:
        """Start the tool discovery service."""
        if self._running:
            return
        
        self._running = True
        
        # Initialize clients
        self._mcp_client = McpClient(settings.mcp_server_url)
        if settings.a2a_agent_enabled:
            self._a2a_client = A2AClient(settings.a2a_agent_url)
        
        # Start discovery loop
        self._discovery_task = asyncio.create_task(self._discovery_loop())
        logger.info("*** Tool Discovery Service started")
    
    async def stop(self) -> None:
        """Stop the tool discovery service."""
        self._running = False
        
        if self._discovery_task:
            self._discovery_task.cancel()
            try:
                await self._discovery_task
            except asyncio.CancelledError:
                pass
        
        if self._mcp_client:
            await self._mcp_client.close()
        if self._a2a_client:
            await self._a2a_client.close()
        
        logger.info("*** Tool Discovery Service stopped")
    
    async def _discovery_loop(self) -> None:
        """Main discovery loop that polls for tools."""
        # Initial delay
        await asyncio.sleep(settings.tool_discovery_initial_delay)
        
        while self._running:
            try:
                # Discover MCP tools
                if not self._state.mcp_discovered:
                    await self._discover_mcp_tools()
                
                # Discover A2A skills
                if settings.a2a_agent_enabled and not self._state.a2a_discovered:
                    await self._discover_a2a_skills()
                
            except Exception as e:
                logger.error(f"Error in discovery loop: {e}")
            
            # Wait for next poll
            await asyncio.sleep(settings.tool_discovery_poll_interval)
    
    async def _discover_mcp_tools(self) -> None:
        """Discover tools from MCP server."""
        if not self._mcp_client:
            return
        
        try:
            logger.debug("*** Polling MCP server for tools...")
            
            tools = await discover_mcp_tools(self._mcp_client)
            
            if not tools:
                self._state.mcp_error = (
                    "MCP server is running but no tools are available. "
                    "Please ensure the MCP service is properly configured."
                )
                logger.warning("*** MCP server returned 0 tools")
                return
            
            with self._lock:
                self._mcp_tools = tools
            
            self._state.mcp_discovered = True
            self._state.mcp_error = None
            logger.info(f"*** Successfully discovered {len(tools)} MCP tools")
            
            # Notify listeners
            self._notify_listeners("MCP", tools)
            
        except Exception as e:
            self._state.mcp_error = (
                f"Unable to connect to MCP server at {settings.mcp_server_url}. "
                f"Error: {e}. Please ensure the service is running."
            )
            logger.warning(f"*** Failed to discover MCP tools: {e}")
    
    async def _discover_a2a_skills(self) -> None:
        """Discover skills from A2A agent."""
        if not self._a2a_client:
            return
        
        try:
            logger.debug("*** Polling A2A agent for skills...")
            
            skills = await discover_a2a_skills(self._a2a_client)
            
            if not skills:
                self._state.a2a_error = (
                    "A2A agent is running but no skills are available. "
                    "Please check the agent configuration."
                )
                logger.warning("*** A2A agent returned 0 skills")
                return
            
            with self._lock:
                self._a2a_tools = skills
            
            self._state.a2a_discovered = True
            self._state.a2a_error = None
            logger.info(f"*** Successfully discovered {len(skills)} A2A skills")
            
            # Notify listeners
            self._notify_listeners("A2A", skills)
            
        except Exception as e:
            self._state.a2a_error = (
                f"Unable to connect to A2A agent at {settings.a2a_agent_url}. "
                f"Error: {e}. Please ensure the service is running."
            )
            logger.warning(f"*** Failed to discover A2A skills: {e}")
    
    @property
    def mcp_tools(self) -> List[McpToolAdapter]:
        """Get discovered MCP tools."""
        with self._lock:
            return list(self._mcp_tools)
    
    @property
    def a2a_tools(self) -> List[A2AToolAdapter]:
        """Get discovered A2A tools."""
        with self._lock:
            return list(self._a2a_tools)
    
    def get_all_tools(self) -> List[ToolAdapter]:
        """Get all discovered tools."""
        with self._lock:
            return list(self._mcp_tools) + list(self._a2a_tools)
    
    def get_tool_by_name(self, name: str) -> Optional[ToolAdapter]:
        """Get a tool by its name."""
        for tool in self.get_all_tools():
            if tool.name == name:
                return tool
        return None
    
    def is_mcp_available(self) -> bool:
        """Check if MCP tools are available."""
        return self._state.mcp_discovered and len(self._mcp_tools) > 0
    
    def is_a2a_available(self) -> bool:
        """Check if A2A tools are available."""
        if not settings.a2a_agent_enabled:
            return True  # Not enabled = not required
        return self._state.a2a_discovered and len(self._a2a_tools) > 0
    
    def are_core_tools_available(self) -> bool:
        """Check if core tools (MCP) are available."""
        return self.is_mcp_available()
    
    def are_all_tools_available(self) -> bool:
        """Check if all configured tools are available."""
        return self.is_mcp_available() and self.is_a2a_available()
    
    def are_any_tools_available(self) -> bool:
        """Check if any tools are available."""
        return len(self.get_all_tools()) > 0
    
    def get_tool_availability_status(self) -> Optional[str]:
        """Get a friendly status message about tool availability."""
        status_parts = []
        
        if not self.is_mcp_available():
            status_parts.append("⚠️ **MCP tools are unavailable**")
            if self._state.mcp_error:
                status_parts.append(f"   → {self._state.mcp_error}")
            status_parts.append("")
        
        if settings.a2a_agent_enabled and not self.is_a2a_available():
            status_parts.append("⚠️ **A2A agent is unavailable**")
            if self._state.a2a_error:
                status_parts.append(f"   → {self._state.a2a_error}")
            status_parts.append("")
        
        if not status_parts:
            return None  # All tools available
        
        status_parts.append(
            "🔄 The system is continuously trying to reconnect. "
            "Please try again in a moment."
        )
        return "\n".join(status_parts)
    
    def get_user_friendly_error(self, requested_action: str) -> str:
        """Get user-friendly error message for missing tools."""
        message_parts = [
            "I'm sorry, but I can't help with that right now.\n"
        ]
        
        lower_action = requested_action.lower()
        
        if not self.is_mcp_available():
            message_parts.append("🔧 **Tool Services**")
            message_parts.append("   Status: ❌ Unavailable")
            if self._state.mcp_error:
                message_parts.append(f"   Reason: {self._state.mcp_error}")
            message_parts.append("")
        
        if settings.a2a_agent_enabled and not self.is_a2a_available():
            message_parts.append("🤖 **Agent Services**")
            message_parts.append("   Status: ❌ Unavailable")
            if self._state.a2a_error:
                message_parts.append(f"   Reason: {self._state.a2a_error}")
            message_parts.append("")
        
        message_parts.append("\n🔄 **What you can do:**")
        message_parts.append("1. Wait a moment - the system is trying to reconnect")
        message_parts.append("2. Check if the backend services are running")
        message_parts.append("3. Try your request again in a few seconds")
        
        return "\n".join(message_parts)
    
    def force_rediscovery(self) -> None:
        """Force re-discovery of all tools."""
        logger.info("*** Forcing tool re-discovery...")
        self._state.mcp_discovered = False
        self._state.a2a_discovered = False
        with self._lock:
            self._mcp_tools.clear()
            self._a2a_tools.clear()
    
    def add_listener(self, listener: ToolDiscoveryListener) -> None:
        """Add a listener for tool discovery events."""
        self._listeners.append(listener)
    
    def remove_listener(self, listener: ToolDiscoveryListener) -> None:
        """Remove a listener."""
        if listener in self._listeners:
            self._listeners.remove(listener)
    
    def _notify_listeners(self, source: str, tools: List[ToolAdapter]) -> None:
        """Notify all listeners about discovered tools."""
        for listener in self._listeners:
            try:
                listener(source, tools)
            except Exception as e:
                logger.error(f"Error notifying listener about tool discovery: {e}")
