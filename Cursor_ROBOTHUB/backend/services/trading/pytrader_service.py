"""
PyTrader MT5 Integration Service
Handles communication with MT5 via PyTrader API
"""
import asyncio
import logging
from typing import Optional, Dict, List, Any
from dataclasses import dataclass
from enum import Enum
import json

logger = logging.getLogger(__name__)


class OrderType(Enum):
    BUY = 0
    SELL = 1
    BUY_LIMIT = 2
    SELL_LIMIT = 3
    BUY_STOP = 4
    SELL_STOP = 5


@dataclass
class TradeOrder:
    symbol: str
    order_type: OrderType
    volume: float
    price: float = 0.0
    stop_loss: float = 0.0
    take_profit: float = 0.0
    comment: str = ""
    magic_number: int = 123456


@dataclass
class AccountInfo:
    balance: float
    equity: float
    profit: float
    margin: float
    margin_free: float
    margin_level: float
    leverage: int
    currency: str


@dataclass
class OpenPosition:
    ticket: int
    symbol: str
    order_type: str
    volume: float
    open_price: float
    current_price: float
    profit: float
    stop_loss: float
    take_profit: float
    comment: str
    open_time: str


class PyTraderService:
    """
    Service for integrating with MT5 via PyTrader API.
    
    The PyTrader EA must be running on the MT5 terminal and listening
    on the configured host/port.
    """
    
    def __init__(self, host: str = "localhost", port: int = 5555):
        self.host = host
        self.port = port
        self.connected = False
        self.api = None
        self._lock = asyncio.Lock()
    
    async def connect(self) -> bool:
        """
        Initialize connection to MT5 via PyTrader.
        Returns True if successful.
        """
        try:
            # Import PyTrader API
            import sys
            sys.path.append("LOCAL API ZIP FOLDER/PyTrader-python-mt4-mt5-trading-api-connector-drag-n-drop-master")
            from Pytrader_API_V4_01 import Pytrader_API
            
            self.api = Pytrader_API()
            self.connected = self.api.Connect(
                server=self.host,
                port=self.port,
                instrument_lookup=[
                    ('EURUSD', 'EURUSD'),
                    ('GBPUSD', 'GBPUSD'),
                    ('USDJPY', 'USDJPY'),
                    ('USDCHF', 'USDCHF'),
                    ('AUDUSD', 'AUDUSD'),
                    ('NZDUSD', 'NZDUSD'),
                    ('USDCAD', 'USDCAD'),
                    ('EURGBP', 'EURGBP'),
                    ('EURJPY', 'EURJPY'),
                    ('GBPJPY', 'GBPJPY'),
                ]
            )
            
            if self.connected:
                logger.info(f"✅ Connected to MT5 via PyTrader at {self.host}:{self.port}")
            else:
                logger.warning(f"⚠️ Failed to connect to MT5 at {self.host}:{self.port}")
            
            return self.connected
            
        except ImportError:
            logger.error("PyTrader API not found. Please install it from the LOCAL API ZIP FOLDER.")
            return False
        except Exception as e:
            logger.error(f"Failed to connect to MT5: {e}")
            return False
    
    async def disconnect(self) -> None:
        """Disconnect from MT5."""
        if self.api and self.connected:
            try:
                self.api.Disconnect()
                self.connected = False
                logger.info("Disconnected from MT5")
            except Exception as e:
                logger.error(f"Error disconnecting: {e}")
    
    async def get_account_info(self) -> Optional[AccountInfo]:
        """Get account information from MT5."""
        if not self.connected or not self.api:
            return None
        
        try:
            async with self._lock:
                info = self.api.Get_static_account_info()
                dynamic = self.api.Get_dynamic_account_info()
                
                return AccountInfo(
                    balance=dynamic.get('balance', 0),
                    equity=dynamic.get('equity', 0),
                    profit=dynamic.get('profit', 0),
                    margin=dynamic.get('margin', 0),
                    margin_free=dynamic.get('margin_free', 0),
                    margin_level=dynamic.get('margin_level', 0),
                    leverage=info.get('leverage', 0),
                    currency=info.get('currency', 'USD')
                )
        except Exception as e:
            logger.error(f"Failed to get account info: {e}")
            return None
    
    async def get_open_positions(self) -> List[OpenPosition]:
        """Get all open positions from MT5."""
        if not self.connected or not self.api:
            return []
        
        try:
            async with self._lock:
                positions = self.api.Get_all_open_positions()
                
                result = []
                for pos in positions:
                    result.append(OpenPosition(
                        ticket=pos.get('ticket', 0),
                        symbol=pos.get('symbol', ''),
                        order_type='BUY' if pos.get('type', 0) == 0 else 'SELL',
                        volume=pos.get('volume', 0),
                        open_price=pos.get('open_price', 0),
                        current_price=pos.get('current_price', 0),
                        profit=pos.get('profit', 0),
                        stop_loss=pos.get('sl', 0),
                        take_profit=pos.get('tp', 0),
                        comment=pos.get('comment', ''),
                        open_time=str(pos.get('open_time', ''))
                    ))
                
                return result
        except Exception as e:
            logger.error(f"Failed to get positions: {e}")
            return []
    
    async def open_trade(self, order: TradeOrder) -> Optional[int]:
        """
        Open a new trade on MT5.
        Returns ticket number if successful.
        """
        if not self.connected or not self.api:
            return None
        
        try:
            async with self._lock:
                result = self.api.Open_order(
                    instrument=order.symbol.replace('/', ''),
                    ordertype=order.order_type.value,
                    volume=order.volume,
                    openprice=order.price,
                    slippage=10,
                    magicnumber=order.magic_number,
                    stoploss=order.stop_loss,
                    takeprofit=order.take_profit,
                    comment=order.comment
                )
                
                if result > 0:
                    logger.info(f"✅ Trade opened: {order.symbol} {order.order_type.name} {order.volume} lots, ticket: {result}")
                    return result
                else:
                    logger.error(f"❌ Failed to open trade: error code {result}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error opening trade: {e}")
            return None
    
    async def close_trade(self, ticket: int) -> bool:
        """Close a trade by ticket number."""
        if not self.connected or not self.api:
            return False
        
        try:
            async with self._lock:
                result = self.api.Close_position_by_ticket(ticket=ticket)
                
                if result:
                    logger.info(f"✅ Trade closed: ticket {ticket}")
                    return True
                else:
                    logger.error(f"❌ Failed to close trade: ticket {ticket}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error closing trade: {e}")
            return False
    
    async def modify_trade(self, ticket: int, stop_loss: float = 0, take_profit: float = 0) -> bool:
        """Modify an existing trade's SL/TP."""
        if not self.connected or not self.api:
            return False
        
        try:
            async with self._lock:
                result = self.api.Set_sl_and_tp_for_position(
                    ticket=ticket,
                    stoploss=stop_loss,
                    takeprofit=take_profit
                )
                
                if result:
                    logger.info(f"✅ Trade modified: ticket {ticket}, SL: {stop_loss}, TP: {take_profit}")
                    return True
                else:
                    logger.error(f"❌ Failed to modify trade: ticket {ticket}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error modifying trade: {e}")
            return False
    
    async def get_tick(self, symbol: str) -> Optional[Dict[str, float]]:
        """Get current tick data for a symbol."""
        if not self.connected or not self.api:
            return None
        
        try:
            async with self._lock:
                tick = self.api.Get_last_tick_info(instrument=symbol.replace('/', ''))
                
                return {
                    'bid': tick.get('bid', 0),
                    'ask': tick.get('ask', 0),
                    'last': tick.get('last', 0),
                    'volume': tick.get('volume', 0),
                    'time': str(tick.get('time', ''))
                }
        except Exception as e:
            logger.error(f"Error getting tick: {e}")
            return None
    
    async def get_bars(self, symbol: str, timeframe: str = 'H1', count: int = 100) -> List[Dict]:
        """Get historical bar data."""
        if not self.connected or not self.api:
            return []
        
        # Timeframe mapping
        tf_map = {
            'M1': 1, 'M5': 5, 'M15': 15, 'M30': 30,
            'H1': 60, 'H4': 240, 'D1': 1440, 'W1': 10080
        }
        
        try:
            async with self._lock:
                bars = self.api.Get_last_x_bars_from_now(
                    instrument=symbol.replace('/', ''),
                    timeframe=tf_map.get(timeframe, 60),
                    nbrofbars=count
                )
                
                return bars if bars else []
        except Exception as e:
            logger.error(f"Error getting bars: {e}")
            return []


# Singleton instance
_pytrader_service: Optional[PyTraderService] = None


def get_pytrader_service() -> PyTraderService:
    """Get or create the PyTrader service instance."""
    global _pytrader_service
    if _pytrader_service is None:
        import os
        host = os.getenv('PYTRADER_HOST', 'localhost')
        port = int(os.getenv('PYTRADER_PORT', '5555'))
        _pytrader_service = PyTraderService(host=host, port=port)
    return _pytrader_service
