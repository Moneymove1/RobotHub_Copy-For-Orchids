"""
MT5 Trading Provider Interface
Abstract interface for MetaTrader 5 integration.
Allows switching between MetaAPI (cloud) and direct VPS connections.
"""
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime


class OrderType(Enum):
    BUY = "buy"
    SELL = "sell"
    BUY_LIMIT = "buy_limit"
    SELL_LIMIT = "sell_limit"
    BUY_STOP = "buy_stop"
    SELL_STOP = "sell_stop"


class PositionType(Enum):
    LONG = "long"
    SHORT = "short"


class ConnectionStatus(Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    ERROR = "error"


@dataclass
class AccountInfo:
    """Trading account information"""
    account_id: str
    broker: str
    balance: float
    equity: float
    margin: float
    free_margin: float
    margin_level: Optional[float]
    leverage: int
    currency: str
    name: str
    server: str
    connected: bool


@dataclass
class Position:
    """Open trading position"""
    ticket: int
    symbol: str
    type: PositionType
    volume: float
    open_price: float
    current_price: float
    stop_loss: Optional[float]
    take_profit: Optional[float]
    swap: float
    profit: float
    open_time: datetime
    magic_number: int
    comment: str


@dataclass
class Order:
    """Pending order"""
    ticket: int
    symbol: str
    type: OrderType
    volume: float
    price: float
    stop_loss: Optional[float]
    take_profit: Optional[float]
    expiration: Optional[datetime]
    magic_number: int
    comment: str


@dataclass
class TradeResult:
    """Result of a trade operation"""
    success: bool
    ticket: Optional[int]
    message: str
    retcode: int
    request_id: Optional[str]


@dataclass
class SymbolInfo:
    """Trading symbol information"""
    symbol: str
    description: str
    point: float
    digits: int
    spread: int
    trade_mode: str
    min_volume: float
    max_volume: float
    volume_step: float
    bid: float
    ask: float


class MT5ProviderInterface(ABC):
    """
    Abstract interface for MT5 trading providers.
    Implement this interface for different backend providers (MetaAPI, VPS, etc.)
    """
    
    @abstractmethod
    async def connect(self, credentials: Dict[str, Any]) -> bool:
        """
        Connect to MT5 account.
        
        Args:
            credentials: Dict containing login, password, server info
            
        Returns:
            True if connection successful
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> bool:
        """Disconnect from MT5 account"""
        pass
    
    @abstractmethod
    async def get_connection_status(self) -> ConnectionStatus:
        """Get current connection status"""
        pass
    
    @abstractmethod
    async def get_account_info(self) -> AccountInfo:
        """Get account information"""
        pass
    
    @abstractmethod
    async def get_positions(self, symbol: Optional[str] = None) -> List[Position]:
        """Get open positions, optionally filtered by symbol"""
        pass
    
    @abstractmethod
    async def get_orders(self, symbol: Optional[str] = None) -> List[Order]:
        """Get pending orders, optionally filtered by symbol"""
        pass
    
    @abstractmethod
    async def get_symbol_info(self, symbol: str) -> SymbolInfo:
        """Get symbol information and current prices"""
        pass
    
    @abstractmethod
    async def place_order(
        self,
        symbol: str,
        order_type: OrderType,
        volume: float,
        price: Optional[float] = None,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None,
        magic_number: int = 0,
        comment: str = ""
    ) -> TradeResult:
        """
        Place a new order.
        
        For market orders, price is optional.
        For pending orders, price is required.
        """
        pass
    
    @abstractmethod
    async def modify_position(
        self,
        ticket: int,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> TradeResult:
        """Modify an open position's SL/TP"""
        pass
    
    @abstractmethod
    async def close_position(
        self,
        ticket: int,
        volume: Optional[float] = None
    ) -> TradeResult:
        """Close a position fully or partially"""
        pass
    
    @abstractmethod
    async def cancel_order(self, ticket: int) -> TradeResult:
        """Cancel a pending order"""
        pass
    
    @abstractmethod
    async def get_candles(
        self,
        symbol: str,
        timeframe: str,
        count: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get historical candle data.
        
        Args:
            symbol: Trading symbol
            timeframe: Timeframe (M1, M5, M15, M30, H1, H4, D1, W1, MN1)
            count: Number of candles to retrieve
            
        Returns:
            List of candle data dicts with open, high, low, close, volume, time
        """
        pass
    
    @abstractmethod
    async def subscribe_quotes(
        self,
        symbols: List[str],
        callback: callable
    ) -> bool:
        """
        Subscribe to real-time price quotes.
        
        Args:
            symbols: List of symbols to subscribe
            callback: Async function called with quote updates
        """
        pass
    
    @abstractmethod
    async def unsubscribe_quotes(self, symbols: List[str]) -> bool:
        """Unsubscribe from price quotes"""
        pass
