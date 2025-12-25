"""
Terminal Service
Manages MT5 Terminal sessions and Guacamole connections.
"""
import uuid
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional

# Mock storage for sessions (in production use Redis/DB)
active_sessions: Dict[str, Any] = {}

class TerminalService:
    def __init__(self):
        self.guacamole_url_base = "http://localhost:8080/guacamole/#/client/"

    async def create_session(self, user_id: str, account_id: str) -> Dict[str, Any]:
        """
        Provisions a new terminal session.
        In a real deployment, this would:
        1. Provision a Docker container with Windows + MT5
        2. Wait for Guacamole to register the connection
        3. Return the connection ID
        """
        session_id = str(uuid.uuid4())
        
        # In a real environment, we would verify the account credentials here
        # and configure the MT5 instance to auto-login.
        
        # Simulate provisioning time
        await asyncio.sleep(2)
        
        session_data = {
            "id": session_id,
            "user_id": user_id,
            "account_id": account_id,
            "status": "active",
            "created_at": datetime.now().isoformat(),
            "guacamole_url": f"{self.guacamole_url_base}{session_id}?token=MOCK_TOKEN",
            "vm_id": f"vm-{session_id[:8]}"
        }
        
        active_sessions[session_id] = session_data
        return session_data

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        return active_sessions.get(session_id)

    async def terminate_session(self, session_id: str) -> bool:
        if session_id in active_sessions:
            # Here we would also stop the Docker container/VM
            del active_sessions[session_id]
            return True
        return False

    async def get_user_session(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Find active session for a user"""
        for session in active_sessions.values():
            if session["user_id"] == user_id:
                return session
        return None

terminal_service = TerminalService()
