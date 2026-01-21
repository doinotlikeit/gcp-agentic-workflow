"""Session state management."""

from typing import Any, Dict, List, Optional
from datetime import datetime
from dataclasses import dataclass, field
import threading
from concurrent.futures import ThreadPoolExecutor

from ..models import AgentMessage


@dataclass
class AgentSessionState:
    """State for an agent session."""
    
    session_id: str
    app_id: str
    user_id: str
    conversation_history: List[AgentMessage] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    current_phase: str = "initial"  # initial, processing, complete
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def add_message(self, message: AgentMessage) -> None:
        """Add a message to the conversation history."""
        self.conversation_history.append(message)
    
    def update_context(self, key: str, value: Any) -> None:
        """Update a context value."""
        self.context[key] = value
    
    def get_context(self, key: str, default: Any = None) -> Any:
        """Get a context value."""
        return self.context.get(key, default)
    
    def clear_context(self) -> None:
        """Clear the context."""
        self.context.clear()


class SessionManager:
    """Thread-safe session manager."""
    
    def __init__(self):
        self._sessions: Dict[str, AgentSessionState] = {}
        self._lock = threading.Lock()
    
    def get_or_create_session(
        self,
        session_id: str,
        app_id: str,
        user_id: str
    ) -> AgentSessionState:
        """Get an existing session or create a new one."""
        with self._lock:
            if session_id not in self._sessions:
                self._sessions[session_id] = AgentSessionState(
                    session_id=session_id,
                    app_id=app_id,
                    user_id=user_id
                )
            return self._sessions[session_id]
    
    def get_session(self, session_id: str) -> Optional[AgentSessionState]:
        """Get an existing session."""
        with self._lock:
            return self._sessions.get(session_id)
    
    def remove_session(self, session_id: str) -> None:
        """Remove a session."""
        with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]
    
    def clear_all(self) -> None:
        """Clear all sessions."""
        with self._lock:
            self._sessions.clear()
    
    def session_count(self) -> int:
        """Get the number of active sessions."""
        with self._lock:
            return len(self._sessions)


# Global session manager instance
session_manager = SessionManager()
