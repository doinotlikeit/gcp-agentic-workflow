"""WebSocket handler for AG-UI protocol."""

import asyncio
import json
import logging
from typing import Dict, Set
from datetime import datetime
import uuid

from fastapi import WebSocket, WebSocketDisconnect

from .config import settings
from .models import AgentMessage, ChatResponse
from .models.session import session_manager
from .agent import ADKAgent, ToolDiscoveryService
from .utils import A2UIBuilder

logger = logging.getLogger(__name__)


class WebSocketHandler:
    """Handler for WebSocket connections using AG-UI protocol."""
    
    def __init__(self, agent: ADKAgent):
        """Initialize the WebSocket handler.
        
        Args:
            agent: ADK agent instance
        """
        self.agent = agent
        self._active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket) -> str:
        """Accept a new WebSocket connection.
        
        Args:
            websocket: WebSocket connection
            
        Returns:
            Connection ID
        """
        await websocket.accept()
        connection_id = str(uuid.uuid4())
        self._active_connections[connection_id] = websocket
        client_info = f"{websocket.client.host}:{websocket.client.port}" if websocket.client else "unknown"
        logger.info(f"🔌 [CONNECT] WebSocket connection established")
        logger.info(f"   ├─ Connection ID: {connection_id}")
        logger.info(f"   ├─ Client: {client_info}")
        logger.info(f"   └─ Active connections: {len(self._active_connections)}")
        return connection_id
    
    async def disconnect(self, connection_id: str) -> None:
        """Handle WebSocket disconnection.
        
        Args:
            connection_id: Connection to disconnect
        """
        if connection_id in self._active_connections:
            del self._active_connections[connection_id]
            logger.info(f"🔌 [DISCONNECT] WebSocket connection closed")
            logger.info(f"   ├─ Connection ID: {connection_id}")
            logger.info(f"   └─ Remaining connections: {len(self._active_connections)}")
    
    async def handle_message(
        self,
        websocket: WebSocket,
        connection_id: str,
        raw_message: str
    ) -> None:
        """Handle incoming WebSocket message.
        
        Args:
            websocket: WebSocket connection
            connection_id: Connection ID
            raw_message: Raw message payload
        """
        try:
            # Log raw incoming message
            truncated = raw_message[:500] + "..." if len(raw_message) > 500 else raw_message
            logger.info(f"📥 [REQUEST FROM UI] Raw message received")
            logger.debug(f"   └─ Payload: {truncated}")
            
            data = json.loads(raw_message)
            message_type = data.get("type")
            logger.info(f"   ├─ Message type: {message_type}")
            logger.info(f"   └─ Connection ID: {connection_id}")
            
            # Handle ping/pong
            if message_type == "ping":
                await self._handle_ping(websocket, connection_id)
                return
            
            # Handle chat messages
            if message_type == "chat":
                await self._handle_chat(websocket, connection_id, data)
                return
            
            logger.warning(f"⚠️ [UNKNOWN] Unrecognized message type: {message_type}")
            
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON message: {e}")
            await self._send_error(websocket, "Invalid message format")
        except Exception as e:
            logger.error(f"Error handling message: {e}", exc_info=True)
            await self._send_error(websocket, "Error processing your message")
    
    async def _handle_ping(self, websocket: WebSocket, connection_id: str = None) -> None:
        """Handle ping message with pong response."""
        logger.debug(f"🏓 [PING] Received ping from UI")
        logger.debug(f"   └─ Connection: {connection_id or 'unknown'}")
        await websocket.send_json({"type": "pong"})
        logger.debug(f"🏓 [PONG] Sent pong response to UI")
    
    async def _handle_chat(
        self,
        websocket: WebSocket,
        connection_id: str,
        data: Dict
    ) -> None:
        """Handle chat message.
        
        Args:
            websocket: WebSocket connection
            connection_id: Connection ID
            data: Parsed message data
        """
        try:
            message_data = data.get("message", {})
            
            session_id = message_data.get("sessionId", connection_id)
            app_id = message_data.get("appId", "generic-agent-app")
            user_id = message_data.get("userId", "anonymous")
            content = message_data.get("content", "")
            
            logger.info(f"💬 [CHAT REQUEST] Processing chat message")
            logger.info(f"   ├─ Session ID: {session_id}")
            logger.info(f"   ├─ App ID: {app_id}")
            logger.info(f"   ├─ User ID: {user_id}")
            logger.info(f"   └─ Content: {content[:100]}{'...' if len(content) > 100 else ''}")
            
            # Get or create session state
            session_state = session_manager.get_or_create_session(
                session_id, app_id, user_id
            )
            
            # Create user message
            user_message = AgentMessage.create_user_message(
                session_id, app_id, user_id, content
            )
            session_state.add_message(user_message)
            
            # Detect read aloud request
            read_aloud = self._detect_read_aloud_request(content)
            processed_content = (
                self._strip_read_aloud_command(content) if read_aloud else content
            )
            
            logger.info(
                f"User wants readAloud: {read_aloud}, "
                f"original: [{content}], processed: [{processed_content}]"
            )
            
            # Process message with agent
            def send_response(response_text: str) -> None:
                asyncio.create_task(
                    self._send_agent_response(
                        websocket, session_id, response_text, read_aloud
                    )
                )
            
            await self.agent.process_message(
                session_state,
                processed_content,
                send_response
            )
            
        except Exception as e:
            logger.error(f"Error handling chat message: {e}", exc_info=True)
            await self._send_error(websocket, "Error processing chat message")
    
    async def _send_agent_response(
        self,
        websocket: WebSocket,
        session_id: str,
        message: str,
        read_aloud: bool = False
    ) -> None:
        """Send an agent response to the client.
        
        Args:
            websocket: WebSocket connection
            session_id: Session ID
            message: Response message (JSON string)
            read_aloud: Whether to include read aloud flag
        """
        try:
            if websocket.client_state.name != "CONNECTED":
                logger.warning("Cannot send message - WebSocket is not connected")
                return
            
            logger.info(f"=== sendMessage called (readAloud={read_aloud}) ===")
            
            # Parse the message to extract A2UI data
            message_data = {
                "sessionId": session_id,
                "type": "agent",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "messageId": str(uuid.uuid4())
            }
            
            # Try to parse as JSON for A2UI data
            try:
                parsed = json.loads(message)
                
                # Check for A2UI format
                if isinstance(parsed, dict):
                    has_a2ui = False
                    data_object = {}
                    
                    # Check for LLM-wrapped format: {"a2ui": {...}, "components": [...]}
                    if "a2ui" in parsed:
                        a2ui_node = parsed["a2ui"]
                        components = (
                            parsed.get("components") or
                            a2ui_node.get("components") or
                            a2ui_node.get("elements")
                        )
                        if components:
                            data_object = {"format": "a2ui", "components": components}
                            has_a2ui = True
                            logger.info("✅ Detected LLM-wrapped A2UI format")
                    
                    # Check for direct A2UI format
                    elif (
                        parsed.get("format") == "a2ui" and
                        "components" in parsed
                    ):
                        data_object = {
                            "format": "a2ui",
                            "components": parsed["components"]
                        }
                        has_a2ui = True
                        logger.info("✅ Detected direct A2UI format")
                    
                    if has_a2ui:
                        message_data["content"] = ""
                        message_data["data"] = data_object
                        logger.info(f"Data object sent to frontend: {data_object}")
                    else:
                        message_data["content"] = message
                        logger.info("Regular text message (no A2UI)")
                else:
                    message_data["content"] = message
                    
            except json.JSONDecodeError:
                # Not JSON, treat as plain text
                message_data["content"] = message
                logger.info("Not JSON, treating as text")
            
            # Add read aloud flag
            if read_aloud:
                message_data["readAloud"] = True
                logger.info("✅ Added readAloud=true to response")
            
            # Build response
            response = {
                "type": "chat",
                "message": message_data
            }
            
            response_str = json.dumps(response)
            truncated_response = response_str[:500] + "..." if len(response_str) > 500 else response_str
            
            logger.info(f"📤 [RESPONSE TO UI] Sending agent response")
            logger.info(f"   ├─ Session ID: {session_id}")
            logger.info(f"   ├─ Message ID: {message_data.get('messageId', 'N/A')}")
            logger.info(f"   ├─ Has A2UI: {'data' in message_data}")
            logger.info(f"   ├─ Read Aloud: {message_data.get('readAloud', False)}")
            logger.debug(f"   └─ Payload: {truncated_response}")
            
            await websocket.send_json(response)
            logger.info(f"✅ [SENT] Message successfully sent to UI")
            
        except Exception as e:
            logger.error(f"Error sending agent response: {e}")
    
    async def _send_error(
        self,
        websocket: WebSocket,
        error_message: str
    ) -> None:
        """Send an error response to the client.
        
        Args:
            websocket: WebSocket connection
            error_message: Error message
        """
        try:
            if websocket.client_state.name != "CONNECTED":
                logger.warning(f"❌ [ERROR] Cannot send error - WebSocket not connected")
                return
            
            response = {
                "type": "error",
                "error": error_message
            }
            logger.error(f"❌ [ERROR TO UI] Sending error response")
            logger.error(f"   └─ Error: {error_message}")
            await websocket.send_json(response)
            logger.info(f"✅ [SENT] Error message sent to UI")
        except Exception as e:
            logger.error(f"❌ [FAILED] Error sending error response: {e}")
    
    def _detect_read_aloud_request(self, message: str) -> bool:
        """Detect if user wants the response read aloud."""
        if not message:
            return False
        
        lower = message.lower().strip()
        patterns = [
            "read results", "read result", "read it", "read that",
            "read response", "read the results", "read out", "read out loud",
            "speak results", "say it", "read aloud", "read this", "and read",
            "say the results", "tell me the results"
        ]
        return any(p in lower for p in patterns)
    
    def _strip_read_aloud_command(self, message: str) -> str:
        """Strip read aloud commands from the message."""
        if not message:
            return ""
        
        import re
        
        phrases = [
            "and read the results", "read the results", "and read results",
            "read out loud", "tell me the results", "say the results",
            "speak results", "read response", "read results", "read result",
            "read aloud", "and read", "read out", "read this", "read that",
            "read it", "say it"
        ]
        
        result = message
        for phrase in phrases:
            result = re.sub(re.escape(phrase), '', result, flags=re.IGNORECASE)
        
        return re.sub(r'\s+', ' ', result).strip()
    
    async def close_all_connections(self) -> None:
        """Close all active WebSocket connections."""
        logger.info(f"Closing {len(self._active_connections)} active connections")
        
        for conn_id, websocket in list(self._active_connections.items()):
            try:
                await websocket.close(code=1001, reason="Server shutdown")
            except Exception as e:
                logger.debug(f"Error closing WebSocket {conn_id}: {e}")
        
        self._active_connections.clear()
