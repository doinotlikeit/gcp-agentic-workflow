"""A2A Tool Adapter - Adapts A2A agent skills to be used by the ADK agent."""

import logging
import re
from typing import Any, Dict, List, Optional

from .a2a_client import A2AClient

logger = logging.getLogger(__name__)


def skill_id_to_tool_name(skill_id: str) -> str:
    """Convert skill ID to a valid tool name.
    
    E.g., "book-hotel" -> "bookHotel"
    
    Args:
        skill_id: Original skill ID
        
    Returns:
        Camel-cased tool name
    """
    if not skill_id:
        return "unknownSkill"
    
    result = []
    capitalize_next = False
    
    for c in skill_id:
        if c in "-_":
            capitalize_next = True
        elif capitalize_next:
            result.append(c.upper())
            capitalize_next = False
        else:
            result.append(c)
    
    return "".join(result)


class A2ASkillDefinition:
    """Represents an A2A skill definition."""
    
    def __init__(self, definition: Dict[str, Any]):
        """Initialize from A2A skill definition.
        
        Args:
            definition: Raw skill definition from A2A agent
        """
        self.id: str = definition.get("id", "unknown")
        self.name: str = definition.get("name", "")
        self.description: str = definition.get("description", "")
        self.input_schema: Dict[str, Any] = definition.get("inputSchema", {})
    
    @property
    def tool_name(self) -> str:
        """Get the tool name (converted from skill ID)."""
        return skill_id_to_tool_name(self.id)
    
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


class A2AToolAdapter:
    """Adapter that wraps A2A skills for use with ADK agents."""
    
    def __init__(self, a2a_client: A2AClient, skill_definition: Dict[str, Any]):
        """Initialize the adapter.
        
        Args:
            a2a_client: A2A client instance
            skill_definition: Skill definition from A2A agent
        """
        self.a2a_client = a2a_client
        self.skill_def = A2ASkillDefinition(skill_definition)
    
    @property
    def name(self) -> str:
        """Get tool name."""
        return self.skill_def.tool_name
    
    @property
    def skill_id(self) -> str:
        """Get original skill ID."""
        return self.skill_def.id
    
    @property
    def skill_name(self) -> str:
        """Get skill display name."""
        return self.skill_def.name
    
    @property
    def description(self) -> str:
        """Get skill description."""
        return self.skill_def.description
    
    def get_function_declaration(self) -> Dict[str, Any]:
        """Get function declaration for Gemini API.
        
        Returns:
            Function declaration dictionary
        """
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.skill_def.get_parameters()
        }
    
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the A2A skill.
        
        Args:
            parameters: Skill parameters
            
        Returns:
            Skill execution result
        """
        try:
            logger.info(
                f"*** Calling A2A skill '{self.skill_name}' ({self.skill_id}) "
                f"with parameters: {parameters}"
            )
            
            result = await self.a2a_client.send_task(self.skill_id, parameters)
            
            if result is None or "error" in result:
                logger.error(f"A2A agent error for skill '{self.skill_id}': {result}")
                return {"error": f"Failed to execute {self.skill_name}"}
            
            logger.info(f"*** A2A skill '{self.skill_name}' returned successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error calling A2A skill '{self.skill_id}': {e}")
            return {"error": str(e)}


async def discover_a2a_skills(a2a_client: A2AClient) -> List[A2AToolAdapter]:
    """Discover all skills from an A2A agent and create adapters.
    
    Args:
        a2a_client: A2A client instance
        
    Returns:
        List of A2A tool adapters
    """
    tools = []
    
    try:
        # Discover the agent
        agent_card = await a2a_client.discover_agent()
        
        if agent_card is None:
            raise RuntimeError("A2A agent not found")
        
        # Get skills
        skills = await a2a_client.get_skills()
        
        logger.info(
            f"*** Discovered {len(skills)} A2A skills from agent "
            f"'{agent_card.get('name')}'"
        )
        
        for skill in skills:
            skill_id = skill.get("id", "unknown")
            skill_name = skill.get("name", "")
            logger.info(f"*** Creating adapter for A2A skill: {skill_name} ({skill_id})")
            tools.append(A2AToolAdapter(a2a_client, skill))
            
    except Exception as e:
        logger.error(f"Failed to discover A2A skills: {e}")
        raise RuntimeError("A2A skill discovery failed") from e
    
    return tools
