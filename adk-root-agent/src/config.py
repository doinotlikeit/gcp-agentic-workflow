"""Configuration management for ADK Root Agent."""

import os
from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Google Cloud Configuration
    google_cloud_project: str = Field(
        default="",
        env="GOOGLE_CLOUD_PROJECT",
        description="Google Cloud Project ID"
    )
    google_cloud_location: str = Field(
        default="us-central1",
        env="GOOGLE_CLOUD_LOCATION",
        description="Google Cloud Location"
    )
    
    # Gemini Model Configuration
    gemini_model: str = Field(
        default="gemini-2.0-flash",
        env="GEMINI_MODEL",
        description="Gemini model name"
    )
    gemini_temperature: float = Field(
        default=0.7,
        env="GEMINI_TEMPERATURE",
        description="Gemini temperature"
    )
    gemini_max_tokens: int = Field(
        default=2048,
        env="GEMINI_MAX_TOKENS",
        description="Maximum tokens for Gemini response"
    )
    
    # Server Configuration
    server_port: int = Field(
        default=8080,
        env="SERVER_PORT",
        description="Application server port"
    )
    websocket_allowed_origins: str = Field(
        default="http://localhost:4200",
        env="WEBSOCKET_ALLOWED_ORIGINS",
        description="Comma-separated list of allowed WebSocket origins"
    )
    
    # MCP Server Configuration
    mcp_server_url: str = Field(
        default="http://localhost:8081",
        env="MCP_SERVER_URL",
        description="MCP server URL"
    )
    
    # A2A Agent Configuration
    a2a_agent_url: str = Field(
        default="http://localhost:8082",
        env="A2A_AGENT_URL",
        description="A2A agent URL"
    )
    a2a_agent_enabled: bool = Field(
        default=True,
        env="A2A_AGENT_ENABLED",
        description="Enable A2A agent discovery"
    )
    
    # Tool Discovery Configuration
    tool_discovery_poll_interval: int = Field(
        default=10,
        env="TOOL_DISCOVERY_POLL_INTERVAL",
        description="Tool discovery poll interval in seconds"
    )
    tool_discovery_initial_delay: int = Field(
        default=2,
        env="TOOL_DISCOVERY_INITIAL_DELAY",
        description="Initial delay before tool discovery in seconds"
    )
    
    # Agent Configuration
    agent_name: str = Field(
        default="GenericRootAgent",
        env="AGENT_NAME",
        description="Agent name"
    )
    agent_description: str = Field(
        default="A generic AI assistant that can discover and use remote tools and agents.",
        env="AGENT_DESCRIPTION",
        description="Agent description"
    )
    
    # Logging Configuration
    log_level: str = Field(
        default="INFO",
        env="LOG_LEVEL",
        description="Logging level"
    )
    
    @property
    def allowed_origins(self) -> List[str]:
        """Get list of allowed WebSocket origins."""
        return [origin.strip() for origin in self.websocket_allowed_origins.split(",")]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
