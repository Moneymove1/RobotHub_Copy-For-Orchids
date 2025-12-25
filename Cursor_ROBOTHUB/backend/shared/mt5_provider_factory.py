"""
MT5 Provider Factory
Creates the appropriate MT5 provider based on configuration.
"""
import os
import logging
from typing import Optional, Dict, Any
from enum import Enum

from .mt5_provider_interface import MT5ProviderInterface

logger = logging.getLogger(__name__)


class ProviderType(Enum):
    """Available MT5 provider types"""
    METAAPI = "metaapi"
    VPS = "vps"


def get_provider(
    provider_type: Optional[ProviderType] = None,
    config: Optional[Dict[str, Any]] = None
) -> MT5ProviderInterface:
    """
    Factory function to create MT5 provider instance.
    
    Args:
        provider_type: Type of provider to create. 
                       If None, defaults to METAAPI or reads from MT5_PROVIDER env var.
        config: Provider-specific configuration.
        
    Returns:
        MT5ProviderInterface implementation
        
    Example:
        # Using MetaAPI (default)
        provider = get_provider()
        await provider.connect({'account_id': 'your-account-id'})
        
        # Explicit MetaAPI with custom token
        provider = get_provider(
            ProviderType.METAAPI,
            {'api_token': 'your-token'}
        )
        
        # Using VPS (future)
        provider = get_provider(
            ProviderType.VPS,
            {'host': 'your-vps-ip', 'port': 22}
        )
    """
    config = config or {}
    
    # Determine provider type
    if provider_type is None:
        env_provider = os.getenv('MT5_PROVIDER', 'metaapi').lower()
        try:
            provider_type = ProviderType(env_provider)
        except ValueError:
            logger.warning(f"Unknown MT5_PROVIDER '{env_provider}', defaulting to metaapi")
            provider_type = ProviderType.METAAPI
    
    # Create provider instance
    if provider_type == ProviderType.METAAPI:
        from .metaapi_provider import MetaAPIProvider
        return MetaAPIProvider(api_token=config.get('api_token'))
    
    elif provider_type == ProviderType.VPS:
        from .vps_provider import VPSProvider
        return VPSProvider(vps_config=config)
    
    else:
        raise ValueError(f"Unknown provider type: {provider_type}")


# Singleton instance for app-wide use
_default_provider: Optional[MT5ProviderInterface] = None


def get_default_provider() -> MT5ProviderInterface:
    """
    Get or create the default MT5 provider instance.
    Uses singleton pattern for efficiency.
    """
    global _default_provider
    
    if _default_provider is None:
        _default_provider = get_provider()
    
    return _default_provider


def set_default_provider(provider: MT5ProviderInterface) -> None:
    """
    Set a custom provider as the default.
    Useful for testing or custom configurations.
    """
    global _default_provider
    _default_provider = provider


async def create_user_provider(user_id: str, credentials: Dict[str, Any]) -> MT5ProviderInterface:
    """
    Create a provider instance for a specific user.
    
    This allows each user to have their own MT5 connection.
    
    Args:
        user_id: User's unique identifier
        credentials: MT5 connection credentials (encrypted in storage)
        
    Returns:
        Connected MT5ProviderInterface instance
    """
    # Get provider type from config or default
    provider = get_provider()
    
    # Connect with user's credentials
    await provider.connect(credentials)
    
    logger.info(f"Created MT5 provider for user {user_id}")
    return provider
