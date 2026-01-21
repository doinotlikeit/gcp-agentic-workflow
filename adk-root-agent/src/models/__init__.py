"""Message and event models for AG-UI protocol."""

from datetime import datetime
from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field
import uuid


class AgentMessage(BaseModel):
    """Message exchanged between client and agent."""
    
    session_id: str = Field(alias="sessionId")
    app_id: str = Field(alias="appId")
    user_id: str = Field(alias="userId")
    message_id: str = Field(alias="messageId")
    timestamp: str
    content: str
    type: Literal["user", "agent"]
    data: Optional[Dict[str, Any]] = None
    read_aloud: Optional[bool] = Field(default=None, alias="readAloud")
    
    class Config:
        populate_by_name = True
    
    @classmethod
    def create_user_message(
        cls,
        session_id: str,
        app_id: str,
        user_id: str,
        content: str
    ) -> "AgentMessage":
        """Create a user message."""
        return cls(
            sessionId=session_id,
            appId=app_id,
            userId=user_id,
            messageId=str(uuid.uuid4()),
            timestamp=datetime.utcnow().isoformat() + "Z",
            content=content,
            type="user"
        )
    
    @classmethod
    def create_agent_message(
        cls,
        session_id: str,
        app_id: str,
        user_id: str,
        content: str,
        data: Optional[Dict[str, Any]] = None,
        read_aloud: bool = False
    ) -> "AgentMessage":
        """Create an agent response message."""
        return cls(
            sessionId=session_id,
            appId=app_id,
            userId=user_id,
            messageId=str(uuid.uuid4()),
            timestamp=datetime.utcnow().isoformat() + "Z",
            content=content,
            type="agent",
            data=data,
            readAloud=read_aloud
        )


class ChatRequest(BaseModel):
    """Incoming chat request from WebSocket."""
    
    type: Literal["chat", "ping"]
    message: Optional[AgentMessage] = None


class ChatResponse(BaseModel):
    """Outgoing chat response to WebSocket."""
    
    type: Literal["chat", "error", "pong"]
    message: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    
    @classmethod
    def create_chat_response(
        cls,
        message: AgentMessage,
        read_aloud: bool = False
    ) -> "ChatResponse":
        """Create a chat response."""
        msg_dict = {
            "sessionId": message.session_id,
            "type": message.type,
            "timestamp": message.timestamp,
            "messageId": message.message_id,
            "content": message.content,
        }
        if message.data:
            msg_dict["data"] = message.data
        if read_aloud:
            msg_dict["readAloud"] = True
        return cls(type="chat", message=msg_dict)
    
    @classmethod
    def create_error_response(cls, error_message: str) -> "ChatResponse":
        """Create an error response."""
        return cls(type="error", error=error_message)
    
    @classmethod
    def create_pong_response(cls) -> "ChatResponse":
        """Create a pong response."""
        return cls(type="pong")


class AgentEvent(BaseModel):
    """Agent event emitted during processing."""
    
    type: Literal["run_started", "run", "chat", "error", "complete"]
    data: Any
    session_id: Optional[str] = Field(default=None, alias="sessionId")
    app_id: Optional[str] = Field(default=None, alias="appId")
    user_id: Optional[str] = Field(default=None, alias="userId")
    
    class Config:
        populate_by_name = True
