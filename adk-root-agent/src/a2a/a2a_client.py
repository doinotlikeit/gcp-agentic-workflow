"""A2A (Agent-to-Agent) client implementation."""

import httpx
import logging
from typing import Any, Dict, List, Optional

from ..config import settings

logger = logging.getLogger(__name__)


class A2AClient:
    """Client for communicating with A2A-enabled agents."""
    
    def __init__(self, server_url: Optional[str] = None):
        """Initialize A2A client.
        
        Args:
            server_url: A2A agent URL. Defaults to settings.a2a_agent_url
        """
        self.server_url = server_url or settings.a2a_agent_url
        self._request_id = 0
        self._client = httpx.AsyncClient(timeout=60.0)  # Longer timeout for agent tasks
        self._agent_card: Optional[Dict[str, Any]] = None
        logger.info(f"A2A Client initialized with server URL: {self.server_url}")
    
    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()
    
    async def discover_agent(self) -> Optional[Dict[str, Any]]:
        """Discover the agent by fetching its Agent Card.
        
        Returns:
            Agent card dictionary or None if discovery fails
        """
        try:
            response = await self._client.get(
                f"{self.server_url}/.well-known/agent.json"
            )
            response.raise_for_status()
            
            self._agent_card = response.json()
            skills_count = len(self._agent_card.get("skills", []))
            logger.info(
                f"Discovered A2A agent: {self._agent_card.get('name')} "
                f"with {skills_count} skills"
            )
            
            return self._agent_card
            
        except httpx.ConnectError as e:
            logger.warning(f"Failed to connect to A2A agent at {self.server_url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error discovering A2A agent: {e}")
            return None
    
    async def get_agent_card(self) -> Optional[Dict[str, Any]]:
        """Get the cached agent card, or discover if not cached.
        
        Returns:
            Agent card dictionary
        """
        if self._agent_card is None:
            await self.discover_agent()
        return self._agent_card
    
    async def get_skills(self) -> List[Dict[str, Any]]:
        """Get the list of skills from the agent card.
        
        Returns:
            List of skill definitions
        """
        card = await self.get_agent_card()
        if card and "skills" in card:
            return card["skills"]
        return []
    
    async def send_task(
        self,
        skill_id: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Send a task to the A2A agent.
        
        Args:
            skill_id: ID of the skill to invoke
            parameters: Task parameters
            
        Returns:
            Task result
        """
        try:
            # Build message with data part containing the parameters
            message = {
                "role": "user",
                "parts": [{
                    "type": "data",
                    "data": parameters,
                    "mimeType": "application/json"
                }]
            }
            
            # Build task params
            params = {
                "message": message,
                "skillId": skill_id
            }
            
            # Make JSON-RPC call
            response = await self._call_method("tasks/send", params)
            
            if response:
                logger.info(f"A2A task completed: {response.get('id')}")
                
                # Extract the result from artifacts
                artifacts = response.get("artifacts", [])
                if artifacts:
                    artifact = artifacts[0]
                    parts = artifact.get("parts", [])
                    if parts:
                        part = parts[0]
                        if part.get("type") == "data":
                            return part.get("data", {})
            
            return response or {}
            
        except Exception as e:
            logger.error(f"Error sending A2A task: {e}")
            return {"error": f"Failed to send task: {e}"}
    
    async def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get the status of a task.
        
        Args:
            task_id: Task ID to query
            
        Returns:
            Task status
        """
        return await self._call_method("tasks/get", {"id": task_id})
    
    async def cancel_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Cancel a task.
        
        Args:
            task_id: Task ID to cancel
            
        Returns:
            Cancellation result
        """
        return await self._call_method("tasks/cancel", {"id": task_id})
    
    async def _call_method(
        self,
        method: str,
        params: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Call a JSON-RPC method on the A2A server.
        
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
            
            logger.debug(f"A2A Request: {request}")
            
            response = await self._client.post(
                f"{self.server_url}/a2a",
                json=request,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            
            result = response.json()
            logger.debug(f"A2A Response: {result}")
            
            # Check for error
            error = result.get("error")
            if error:
                logger.error(f"A2A Error: {error}")
                error_message = error.get("message", "Unknown error") if isinstance(error, dict) else str(error)
                return {"error": error_message}
            
            return result.get("result")
            
        except httpx.ConnectError as e:
            logger.warning(f"Failed to connect to A2A agent at {self.server_url}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error calling A2A method {method}: {e}")
            return None
    
    async def is_available(self) -> bool:
        """Check if the A2A server is available.
        
        Returns:
            True if server is available
        """
        try:
            card = await self.discover_agent()
            return card is not None
        except Exception:
            return False
