"""
Guacamole Service - MT5 Terminal Streaming
Manages Apache Guacamole sessions for embedded MT5 terminals
Handles VM allocation, session creation, and token generation
"""
import asyncio
import logging
from typing import Dict, Optional, Any
import jwt
import time
from datetime import datetime, timedelta
import os
import json
import hashlib
import base64
import uuid
import aiohttp

from app.models.vm_resource import VmResource
from app.services.encryption_service import decrypt_password

logger = logging.getLogger(__name__)


class GuacamoleService:
    """Service for integrating Apache Guacamole for real MT4/MT5 terminals"""
    
    def __init__(self):
        self.guacamole_url = os.getenv('GUACAMOLE_URL', 'http://localhost:8080/guacamole')
        self.guacamole_secret = os.getenv('GUACAMOLE_SECRET', 'your-guacamole-secret-key-change-in-production')
        self.session_timeout = 14400  # 4 hours
        
        # VM Pool configuration
        self.vm_pool_enabled = os.getenv('VM_POOL_ENABLED', 'false').lower() == 'true'
        self.vm_default_host = os.getenv('VM_HOST', 'localhost')
        self.vm_default_username = os.getenv('VM_USERNAME', 'mtuser')
        self.vm_default_password = os.getenv('VM_PASSWORD', 'SecurePassword123!')
        
        # Active sessions cache
        self._active_sessions: Dict[str, Dict] = {}
    
    async def create_mt_session(
        self, 
        db: Any, # AsyncSession
        account_id: str,
        platform: str,  # 'mt4' or 'mt5'
        user_id: str
    ) -> Dict[str, Any]:
        """
        Create a Guacamole session for MT4/MT5 terminal access
        
        Returns:
            Dict containing session_id, guacamole_url, vm_info, expires_at, status
        """
        
        logger.info(f"Creating MT session for user {user_id}, account {account_id}, platform {platform}")
        
        try:
            # 1. Allocate or get VM for this user
            vm_info = await self._allocate_vm(db, platform, user_id, account_id)
            
            # 2. Configure MT on the VM (in production, this sets up auto-login)
            await self._configure_mt_on_vm(vm_info, account_id, platform)
            
            # 3. Generate Guacamole connection token
            connection_token = self._generate_guacamole_token(vm_info, platform)
            
            # 4. Create session info
            session_id = f"mt_{platform}_{account_id}_{int(time.time())}"
            expires_at = datetime.utcnow() + timedelta(seconds=self.session_timeout)
            
            session_data = {
                "session_id": session_id,
                "guacamole_url": f"{self.guacamole_url}/#/client/{connection_token}",
                "vm_info": {
                    "id": vm_info["id"],
                    "host": vm_info["host"],
                    "platform": platform,
                    "status": vm_info.get("status", "running")
                },
                "expires_at": expires_at.isoformat(),
                "status": "active",
                "created_at": datetime.utcnow().isoformat()
            }
            
            # Cache session
            self._active_sessions[session_id] = session_data
            
            logger.info(f"MT session created: {session_id}")
            
            return session_data
            
        except Exception as e:
            logger.error(f"Failed to create MT session: {e}")
            raise
    
    async def _allocate_vm(
        self, 
        db: Any, # AsyncSession
        platform: str, 
        user_id: str,
        account_id: str
    ) -> Dict[str, Any]:
        """
        Allocate a Windows VM with MT installed
        
        Using real VM pool in database
        """
        
        logger.info(f"Allocating VM for user {user_id} on platform {platform}")
        
        # Check if user already has a VM for this account
        existing_vm = await VmResource.get_by_user_account(db, uuid.UUID(user_id), uuid.UUID(account_id))
        if existing_vm:
            logger.info(f"Using existing VM {existing_vm.id} for user {user_id}")
            return {
                "id": str(existing_vm.id),
                "host": existing_vm.host,
                "port": existing_vm.port,
                "username": existing_vm.username,
                "password": decrypt_password(existing_vm.password_encrypted),
                "platform": platform,
                "status": existing_vm.status
            }

        if self.vm_pool_enabled:
            # Try to get an available VM from pool
            vm = await VmResource.get_available(db, platform)
            
            if not vm:
                # In a real system, we might trigger a new VM provisioning here
                # For now, raise error or fallback
                raise Exception("No available VMs in the pool")
            
            # Allocate it
            await VmResource.allocate_to_user(db, vm.id, uuid.UUID(user_id), uuid.UUID(account_id))
            
            return {
                "id": str(vm.id),
                "host": vm.host,
                "port": vm.port,
                "username": vm.username,
                "password": decrypt_password(vm.password_encrypted),
                "platform": platform,
                "status": "allocated"
            }
        else:
            # Development/Demo mode: Use mock VM
            return {
                "id": f"demo-vm-{platform}",
                "host": self.vm_default_host,
                "port": 3389,
                "username": self.vm_default_username,
                "password": self.vm_default_password,
                "platform": platform,
                "status": "running",
                "allocated_at": datetime.utcnow().isoformat()
            }
    
    async def _configure_mt_on_vm(
        self, 
        vm_info: Dict[str, Any], 
        account_id: str,
        platform: str
    ):
        """
        Configure MT4/MT5 on the VM with auto-login and EA attachment
        
        In production, this would:
        1. Connect to VM via WinRM/SSH
        2. Copy PyTrader EA to MT Experts folder
        3. Create MT config file for auto-login
        4. Configure EA to attach to chart on startup
        5. Ensure MT auto-starts with Windows
        """
        
        logger.info(f"Configuring {platform.upper()} on VM {vm_info['id']} for account {account_id}")
        
        # Simulate configuration time
        await asyncio.sleep(0.5)
        
        # In production:
        # 1. Get account credentials from database
        # 2. SSH/WinRM into VM
        # 3. Update MT config files
        # 4. Restart MT if needed
        
        logger.info(f"{platform.upper()} configured on VM {vm_info['id']}")
    
    def _generate_guacamole_token(
        self, 
        vm_info: Dict[str, Any],
        platform: str
    ) -> str:
        """
        Generate a JWT token for Guacamole authentication
        
        This token contains RDP connection parameters for the VM
        """
        
        # JWT payload for Guacamole HMAC authentication
        payload = {
            "exp": int(time.time()) + self.session_timeout,
            "iat": int(time.time()),
            "nbf": int(time.time()),
            "sub": f"mt_{platform}_{vm_info['id']}",
            "iss": "robotraderhub",
            "aud": "guacamole",
            
            # Guacamole connection parameters
            "GUAC_ID": f"mt_{platform}_{vm_info['id']}",
            "guac.username": vm_info["username"],
            "guac.password": vm_info["password"],
            "guac.protocol": "rdp",
            "guac.hostname": vm_info["host"],
            "guac.port": str(vm_info.get("port", 3389)),
            
            # Display settings
            "guac.width": "1920",
            "guac.height": "1080",
            "guac.dpi": "96",
            "guac.color-depth": "32",
            
            # RDP enhancements
            "guac.enable-wallpaper": "true",
            "guac.enable-theming": "true",
            "guac.enable-font-smoothing": "true",
            "guac.enable-full-window-drag": "true",
            "guac.enable-desktop-composition": "true",
            "guac.enable-menu-animations": "true",
            
            # Security
            "guac.ignore-cert": "true",  # For self-signed certs
            "guac.security": "any",  # nla, tls, rdp, any
            
            # Timezone (adjust based on user preference)
            "guac.timezone": "Etc/UTC",
            
            # Disable clipboard for security (optional)
            "guac.disable-copy": "false",
            "guac.disable-paste": "false"
        }
        
        # Sign with HMAC
        token = jwt.encode(payload, self.guacamole_secret, algorithm='HS256')
        
        # URL-safe base64 encoding for use in URL
        return base64.urlsafe_b64encode(token.encode() if isinstance(token, str) else token).decode()
    
    async def revoke_session(self, session_id: str) -> bool:
        """
        Revoke/terminate a Guacamole session
        
        This would:
        1. Invalidate the session token
        2. Optionally terminate the RDP connection
        3. Release VM back to pool (if applicable)
        """
        
        logger.info(f"Revoking session: {session_id}")
        
        if session_id in self._active_sessions:
            del self._active_sessions[session_id]
        
        # In production:
        # 1. Call Guacamole REST API to kill connection
        # 2. Update VM status in pool
        
        return True
    
    async def get_session_status(self, session_id: str) -> Optional[Dict]:
        """Get status of a specific session"""
        
        if session_id in self._active_sessions:
            session = self._active_sessions[session_id]
            
            # Check if expired
            expires_at = datetime.fromisoformat(session["expires_at"])
            if datetime.utcnow() > expires_at:
                session["status"] = "expired"
            
            return session
        
        return None
    
    async def refresh_session(self, session_id: str) -> Optional[Dict]:
        """Extend session expiration"""
        
        if session_id in self._active_sessions:
            session = self._active_sessions[session_id]
            
            # Extend by session timeout
            new_expires = datetime.utcnow() + timedelta(seconds=self.session_timeout)
            session["expires_at"] = new_expires.isoformat()
            
            logger.info(f"Session {session_id} refreshed until {new_expires}")
            
            return session
        
        return None
    
    async def get_all_active_sessions(self, user_id: Optional[str] = None) -> list:
        """Get all active sessions, optionally filtered by user"""
        
        sessions = []
        now = datetime.utcnow()
        
        for session_id, session in self._active_sessions.items():
            # Check expiration
            expires_at = datetime.fromisoformat(session["expires_at"])
            if now > expires_at:
                continue
            
            # Filter by user if specified
            if user_id and user_id not in session_id:
                continue
            
            sessions.append(session)
        
        return sessions
    
    async def health_check(self) -> Dict[str, Any]:
        """Check Guacamole service health"""
        
        try:
            async with aiohttp.ClientSession() as http:
                async with http.get(f"{self.guacamole_url}/api/", timeout=5) as response:
                    if response.status == 200:
                        return {
                            "status": "healthy",
                            "guacamole_url": self.guacamole_url,
                            "active_sessions": len(self._active_sessions)
                        }
        except Exception as e:
            logger.warning(f"Guacamole health check failed: {e}")
        
        return {
            "status": "unavailable",
            "guacamole_url": self.guacamole_url,
            "active_sessions": len(self._active_sessions),
            "message": "Guacamole server not responding (may still work with demo mode)"
        }


# Singleton instance
_guacamole_service: Optional[GuacamoleService] = None


def get_guacamole_service() -> GuacamoleService:
    """Get singleton Guacamole service instance"""
    global _guacamole_service
    if _guacamole_service is None:
        _guacamole_service = GuacamoleService()
    return _guacamole_service
