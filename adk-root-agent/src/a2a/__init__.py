"""A2A (Agent-to-Agent) client and tool adapters."""

from .a2a_client import A2AClient
from .a2a_tool_adapter import A2AToolAdapter, A2ASkillDefinition, discover_a2a_skills

__all__ = ["A2AClient", "A2AToolAdapter", "A2ASkillDefinition", "discover_a2a_skills"]
