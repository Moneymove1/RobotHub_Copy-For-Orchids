"""
Strategy Version Service
Manages versioned trading strategies with A/B testing capability
"""
import hashlib
import json
import logging
import random
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass
from cryptography.fernet import Fernet
import base64
import os

logger = logging.getLogger(__name__)


@dataclass
class StrategyVersion:
    """Represents a strategy version with encrypted weights"""
    id: str
    name: str
    version: str
    description: str
    weights_encrypted: bytes
    weights_hash: str
    min_confidence: float
    enabled: bool
    rollout_percentage: float  # For A/B testing
    created_at: datetime
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "weights_hash": self.weights_hash,
            "min_confidence": self.min_confidence,
            "enabled": self.enabled,
            "rollout_percentage": self.rollout_percentage,
            "created_at": self.created_at.isoformat()
        }


class StrategyVersionService:
    """
    Service for managing strategy versions
    Supports A/B testing and gradual rollouts
    """
    
    def __init__(self, encryption_key: Optional[str] = None):
        """
        Initialize with encryption key
        
        Args:
            encryption_key: Key for Fernet encryption of weights
        """
        key = encryption_key or os.getenv("STRATEGY_ENCRYPTION_KEY")
        
        if key:
            # Ensure key is 32 bytes for Fernet
            key_bytes = hashlib.sha256(key.encode()).digest()
            self.cipher = Fernet(base64.urlsafe_b64encode(key_bytes))
        else:
            self.cipher = None
            logger.warning("No encryption key - strategy weights will not be encrypted")
        
        # In-memory cache of versions
        self._versions: Dict[str, StrategyVersion] = {}
        self._active_version: Optional[str] = None
        
        # A/B testing state
        self._user_assignments: Dict[str, str] = {}  # user_id -> version_id
    
    def encrypt_weights(self, weights: Dict) -> bytes:
        """Encrypt strategy weights"""
        if not self.cipher:
            # Return JSON bytes if no encryption
            return json.dumps(weights).encode()
        
        weights_json = json.dumps(weights, sort_keys=True)
        return self.cipher.encrypt(weights_json.encode())
    
    def decrypt_weights(self, encrypted: bytes) -> Dict:
        """Decrypt strategy weights"""
        if not self.cipher:
            return json.loads(encrypted.decode())
        
        decrypted = self.cipher.decrypt(encrypted)
        return json.loads(decrypted.decode())
    
    def generate_weights_hash(self, weights: Dict) -> str:
        """Generate hash for weight verification"""
        weights_str = json.dumps(weights, sort_keys=True)
        return hashlib.sha256(weights_str.encode()).hexdigest()
    
    async def create_version(
        self,
        name: str,
        version: str,
        description: str,
        weights: Dict,
        min_confidence: float = 60.0,
        rollout_percentage: float = 100.0
    ) -> StrategyVersion:
        """
        Create a new strategy version
        
        Args:
            name: Strategy name
            version: Version string (e.g., "1.0.0")
            description: Description of changes
            weights: Strategy weights (will be encrypted)
            min_confidence: Minimum confidence for signals
            rollout_percentage: Percentage of users to apply this version to
        """
        version_id = f"sv_{name}_{version}_{int(datetime.utcnow().timestamp())}"
        
        # Encrypt weights
        encrypted = self.encrypt_weights(weights)
        weights_hash = self.generate_weights_hash(weights)
        
        strategy = StrategyVersion(
            id=version_id,
            name=name,
            version=version,
            description=description,
            weights_encrypted=encrypted,
            weights_hash=weights_hash,
            min_confidence=min_confidence,
            enabled=False,  # Not enabled by default
            rollout_percentage=rollout_percentage,
            created_at=datetime.utcnow()
        )
        
        self._versions[version_id] = strategy
        logger.info(f"Created strategy version: {name} v{version} ({version_id})")
        
        return strategy
    
    async def enable_version(self, version_id: str) -> bool:
        """Enable a strategy version"""
        version = self._versions.get(version_id)
        if not version:
            return False
        
        version.enabled = True
        logger.info(f"Enabled strategy version: {version_id}")
        return True
    
    async def disable_version(self, version_id: str) -> bool:
        """Disable a strategy version"""
        version = self._versions.get(version_id)
        if not version:
            return False
        
        version.enabled = False
        
        # Clear user assignments to this version
        self._user_assignments = {
            uid: vid for uid, vid in self._user_assignments.items()
            if vid != version_id
        }
        
        logger.info(f"Disabled strategy version: {version_id}")
        return True
    
    async def set_active_version(self, version_id: str) -> bool:
        """Set the primary active version (100% rollout)"""
        version = self._versions.get(version_id)
        if not version:
            return False
        
        # Disable other versions as primary
        for vid, v in self._versions.items():
            if vid != version_id:
                v.rollout_percentage = 0.0
        
        version.rollout_percentage = 100.0
        version.enabled = True
        self._active_version = version_id
        
        logger.info(f"Set active strategy version: {version_id}")
        return True
    
    async def set_rollout_percentage(
        self,
        version_id: str,
        percentage: float
    ) -> bool:
        """Set A/B testing rollout percentage for a version"""
        version = self._versions.get(version_id)
        if not version:
            return False
        
        version.rollout_percentage = max(0.0, min(100.0, percentage))
        logger.info(f"Set rollout for {version_id}: {version.rollout_percentage}%")
        return True
    
    async def get_version_for_user(self, user_id: str) -> Optional[StrategyVersion]:
        """
        Get the appropriate strategy version for a user
        
        Uses A/B testing assignment if multiple versions are enabled
        """
        # Check if user already assigned
        if user_id in self._user_assignments:
            assigned_id = self._user_assignments[user_id]
            if assigned_id in self._versions:
                return self._versions[assigned_id]
        
        # Get enabled versions
        enabled = [v for v in self._versions.values() if v.enabled]
        
        if not enabled:
            return None
        
        if len(enabled) == 1:
            return enabled[0]
        
        # A/B testing: assign based on rollout percentages
        # Use deterministic assignment based on user_id for consistency
        user_hash = int(hashlib.md5(user_id.encode()).hexdigest(), 16) % 100
        
        cumulative = 0.0
        for version in enabled:
            cumulative += version.rollout_percentage
            if user_hash < cumulative:
                self._user_assignments[user_id] = version.id
                return version
        
        # Fallback to first enabled
        return enabled[0]
    
    async def get_weights_for_user(self, user_id: str) -> Optional[Dict]:
        """Get decrypted weights for a user's assigned version"""
        version = await self.get_version_for_user(user_id)
        if not version:
            return None
        
        return self.decrypt_weights(version.weights_encrypted)
    
    async def get_encrypted_weights_for_user(self, user_id: str) -> Optional[bytes]:
        """Get encrypted weights for a user's assigned version"""
        version = await self.get_version_for_user(user_id)
        if not version:
            return None
        
        return version.weights_encrypted
    
    async def list_versions(self, name: Optional[str] = None) -> List[StrategyVersion]:
        """List all versions, optionally filtered by name"""
        versions = list(self._versions.values())
        
        if name:
            versions = [v for v in versions if v.name == name]
        
        return sorted(versions, key=lambda v: v.created_at, reverse=True)
    
    async def get_version(self, version_id: str) -> Optional[StrategyVersion]:
        """Get a specific version by ID"""
        return self._versions.get(version_id)
    
    async def delete_version(self, version_id: str) -> bool:
        """Delete a strategy version"""
        if version_id not in self._versions:
            return False
        
        del self._versions[version_id]
        
        # Clear assignments
        self._user_assignments = {
            uid: vid for uid, vid in self._user_assignments.items()
            if vid != version_id
        }
        
        if self._active_version == version_id:
            self._active_version = None
        
        logger.info(f"Deleted strategy version: {version_id}")
        return True
    
    async def get_ab_test_stats(self) -> Dict[str, Any]:
        """Get A/B testing statistics"""
        enabled = [v for v in self._versions.values() if v.enabled]
        
        stats = {
            "total_versions": len(self._versions),
            "enabled_versions": len(enabled),
            "active_version": self._active_version,
            "user_assignments": len(self._user_assignments),
            "versions": []
        }
        
        for v in enabled:
            assigned_users = sum(
                1 for vid in self._user_assignments.values()
                if vid == v.id
            )
            stats["versions"].append({
                "id": v.id,
                "name": v.name,
                "version": v.version,
                "rollout_percentage": v.rollout_percentage,
                "assigned_users": assigned_users
            })
        
        return stats


# Singleton instance
strategy_version_service = StrategyVersionService()

