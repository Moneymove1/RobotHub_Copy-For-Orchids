"""
Shared utilities and services for backend microservices.
Contains common utilities, interfaces, and MT5 providers.
"""
from .mt5_provider_interface import (
    MT5ProviderInterface,
    AccountInfo,
    Position,
    Order,
    TradeResult,
    SymbolInfo,
    OrderType,
    PositionType,
    ConnectionStatus,
)
from .mt5_provider_factory import (
    ProviderType,
    get_provider,
    get_default_provider,
    set_default_provider,
    create_user_provider,
)

__all__ = [
    # Interface
    'MT5ProviderInterface',
    'AccountInfo',
    'Position',
    'Order',
    'TradeResult',
    'SymbolInfo',
    'OrderType',
    'PositionType',
    'ConnectionStatus',
    # Factory
    'ProviderType',
    'get_provider',
    'get_default_provider',
    'set_default_provider',
    'create_user_provider',
]
