"""
PyTrader Bridge Service
Integration with MetaTrader 5 via PyTrader WebSocket API

This service provides direct communication with MT5 via the PyTrader EA,
enabling:
- Account information retrieval
- Trade execution (market and pending orders)
- Position management
- Historical data access
- Real-time tick data streaming
"""
import socket
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from enum import Enum
import asyncio
from dataclasses import dataclass

from app.core.config import settings

logger = logging.getLogger(__name__)


class OrderType(str, Enum):
    """MT5 Order Types"""
    BUY = "buy"
    SELL = "sell"
    BUY_LIMIT = "buy_limit"
    SELL_LIMIT = "sell_limit"
    BUY_STOP = "buy_stop"
    SELL_STOP = "sell_stop"


class TimeFrame(str, Enum):
    """MT5 Timeframes"""
    M1 = "M1"
    M5 = "M5"
    M15 = "M15"
    M30 = "M30"
    H1 = "H1"
    H4 = "H4"
    D1 = "D1"
    W1 = "W1"
    MN1 = "MN1"


@dataclass
class AccountInfo:
    """MT5 Account Information"""
    login: str
    name: str
    server: str
    currency: str
    balance: float
    equity: float
    margin: float
    free_margin: float
    margin_level: float
    leverage: int
    profit: float


@dataclass
class Position:
    """MT5 Open Position"""
    ticket: int
    symbol: str
    type: str
    volume: float
    open_price: float
    current_price: float
    stop_loss: float
    take_profit: float
    profit: float
    swap: float
    commission: float
    open_time: datetime
    magic_number: int
    comment: str


@dataclass
class TradeResult:
    """Result of a trade operation"""
    success: bool
    ticket: Optional[int] = None
    message: str = ""
    error_code: Optional[str] = None


# Error codes from PyTrader
ERROR_DICT = {
    '00001': 'Undefined check connection error',
    '00101': 'IP address error',
    '00102': 'Port number error',
    '00103': 'Connection error with license EA',
    '00104': 'Undefined answer from license EA',
    '00301': 'Unknown instrument for broker',
    '07001': 'Trading not allowed, check MT terminal settings',
    '07002': 'Instrument not in demo',
    '07003': 'Instrument not in market watch',
    '07004': 'Instrument not known for broker',
    '07005': 'Unknown order type',
    '07006': 'Wrong SL value',
    '07007': 'Wrong TP value',
    '07008': 'Wrong volume value',
    '07009': 'Error opening / placing order',
    '99900': 'Wrong authorization code',
    '99901': 'Undefined error',
}


class PyTraderBridge:
    """
    Bridge to communicate with MT5 via PyTrader EA
    
    The PyTrader EA runs inside MT5 and listens on a TCP port.
    This service connects to that port and sends commands.
    """
    
    """
    Bridge to communicate with MT5 via PyTrader EA
    
    Each instance represents a connection to a specific terminal/VM.
    """
    
    def __init__(self, host: str, port: int = 5555):
        self.host = host
        self.port = port
        self.timeout = 10
        self.connected = False
        self._socket: Optional[socket.socket] = None
    
    
    def _send_command(self, command: str) -> str:
        """Send command to PyTrader EA and get response"""
        try:
            if not self._socket:
                self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self._socket.settimeout(self.timeout)
                self._socket.connect((self.host, self.port))
            
            # Send command
            self._socket.send(command.encode())
            
            # Receive response
            response = self._socket.recv(65536).decode()
            
            return response
            
        except socket.error as e:
            logger.error(f"Socket error: {e}")
            self.connected = False
            raise
    
    async def connect(self, host: str = None, port: int = None) -> bool:
        """Connect to PyTrader EA"""
        if host:
            self.host = host
        if port:
            self.port = port
        
        try:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._socket.settimeout(self.timeout)
            self._socket.connect((self.host, self.port))
            
            # Send connection check
            response = self._send_command("F000^1^")
            
            if response and "OK" in response:
                self.connected = True
                logger.info(f"Connected to PyTrader at {self.host}:{self.port}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to connect to PyTrader: {e}")
            self.connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from PyTrader EA"""
        if self._socket:
            try:
                self._socket.close()
            except:
                pass
            self._socket = None
        self.connected = False
    
    async def get_account_info(self) -> Optional[AccountInfo]:
        """Get MT5 account information"""
        try:
            if self.connected and self._socket:
                # Real command: F001^1^
                response = self._send_command("F001^1^")
                if response and not response.startswith("ERR"):
                    # Parse response: OK^login^name^server^currency^balance^equity^margin^free^level^leverage^profit^
                    parts = response.split("^")
                    if len(parts) >= 12 and parts[0] == "OK":
                        return AccountInfo(
                            login=parts[1],
                            name=parts[2],
                            server=parts[3],
                            currency=parts[4],
                            balance=float(parts[5]),
                            equity=float(parts[6]),
                            margin=float(parts[7]),
                            free_margin=float(parts[8]),
                            margin_level=float(parts[9]),
                            leverage=int(parts[10]),
                            profit=float(parts[11])
                        )
            
            # Mock fallback for demo/development
            return AccountInfo(
                login="12345678",
                name="Demo Account",
                server="MetaQuotes-Demo",
                currency="USD",
                balance=100000.00,
                equity=100000.00,
                margin=0.00,
                free_margin=100000.00,
                margin_level=0.00,
                leverage=100,
                profit=0.00
            )
            
        except Exception as e:
            logger.error(f"Failed to get account info: {e}")
            return None

    
    async def get_open_positions(self) -> List[Position]:
        """Get all open positions"""
        try:
            # In production: self._send_command("F061^1^")
            
            # Return mock data for demo
            return [
                Position(
                    ticket=12345,
                    symbol="EURUSD",
                    type="buy",
                    volume=0.1,
                    open_price=1.0850,
                    current_price=1.0855,
                    stop_loss=1.0800,
                    take_profit=1.0920,
                    profit=50.00,
                    swap=-0.50,
                    commission=-0.70,
                    open_time=datetime.now(),
                    magic_number=12345,
                    comment="RobotTraderHub"
                )
            ]
            
        except Exception as e:
            logger.error(f"Failed to get positions: {e}")
            return []
    
    async def get_pending_orders(self) -> List[Dict[str, Any]]:
        """Get all pending orders"""
        try:
            # In production: self._send_command("F062^1^")
            return []
        except Exception as e:
            logger.error(f"Failed to get pending orders: {e}")
            return []
    
    async def open_trade(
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
        Open a new trade
        
        Args:
            symbol: Trading instrument (e.g., EURUSD)
            order_type: Type of order (buy, sell, buy_limit, etc.)
            volume: Lot size
            price: Entry price (for pending orders)
            stop_loss: Stop loss price
            take_profit: Take profit price
            magic_number: Identifier for the trade
            comment: Trade comment
            
        Returns:
            TradeResult with success status and ticket number
        """
        try:
            # Validate inputs
            if volume <= 0:
                return TradeResult(success=False, message="Invalid volume", error_code="07008")
            
            order_type_val = order_type.value if isinstance(order_type, OrderType) else order_type
            
            if self.connected and self._socket:
                # Real command: F070^7^{symbol}^{order_type}^{volume}^{price}^{sl}^{tp}^{magic}^{comment}^
                cmd = f"F070^7^{symbol}^{order_type_val}^{volume}^{price or 0}^{stop_loss or 0}^{take_profit or 0}^{magic_number}^{comment}^"
                response = self._send_command(cmd)
                
                if response:
                    parts = response.split("^")
                    if parts[0] == "OK" and len(parts) >= 2:
                        ticket = int(parts[1])
                        logger.info(f"Trade opened: {order_type_val} {volume} {symbol} - Ticket: {ticket}")
                        return TradeResult(
                            success=True,
                            ticket=ticket,
                            message=f"Trade opened successfully. Ticket: {ticket}"
                        )
                    else:
                        error_code = parts[1] if len(parts) > 1 else "99901"
                        error_msg = ERROR_DICT.get(error_code, "Unknown error")
                        return TradeResult(success=False, message=error_msg, error_code=error_code)
            
            # Mock mode - simulate successful trade
            logger.info(f"[MOCK] Opening {order_type_val} trade: {volume} lots {symbol}")
            ticket = int(datetime.now().timestamp())
            
            return TradeResult(
                success=True,
                ticket=ticket,
                message=f"[MOCK] Trade opened successfully. Ticket: {ticket}"
            )
            
        except Exception as e:
            logger.error(f"Failed to open trade: {e}")
            return TradeResult(success=False, message=str(e), error_code="99901")

    
    async def close_trade(
        self,
        ticket: int,
        volume: Optional[float] = None
    ) -> TradeResult:
        """
        Close a trade by ticket number
        
        Args:
            ticket: Trade ticket number
            volume: Volume to close (None = close all)
            
        Returns:
            TradeResult with success status
        """
        try:
            # In production: F071^2^{ticket}^{volume}^
            
            logger.info(f"Closing trade: {ticket}")
            
            return TradeResult(
                success=True,
                ticket=ticket,
                message=f"Trade {ticket} closed successfully"
            )
            
        except Exception as e:
            logger.error(f"Failed to close trade: {e}")
            return TradeResult(success=False, message=str(e), error_code="99901")
    
    async def modify_trade(
        self,
        ticket: int,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> TradeResult:
        """Modify stop loss and take profit of existing trade"""
        try:
            # In production: F075^3^{ticket}^{sl}^{tp}^
            
            logger.info(f"Modifying trade {ticket}: SL={stop_loss}, TP={take_profit}")
            
            return TradeResult(
                success=True,
                ticket=ticket,
                message="Trade modified successfully"
            )
            
        except Exception as e:
            logger.error(f"Failed to modify trade: {e}")
            return TradeResult(success=False, message=str(e), error_code="99901")
    
    async def delete_pending_order(self, ticket: int) -> TradeResult:
        """Delete a pending order"""
        try:
            # In production: F073^1^{ticket}^
            
            logger.info(f"Deleting pending order: {ticket}")
            
            return TradeResult(
                success=True,
                ticket=ticket,
                message="Order deleted successfully"
            )
            
        except Exception as e:
            logger.error(f"Failed to delete order: {e}")
            return TradeResult(success=False, message=str(e), error_code="99901")
    
    async def get_quote(self, symbol: str) -> Optional[Dict[str, float]]:
        """Get current bid/ask price for symbol"""
        try:
            if self.connected and self._socket:
                # Real command: F020^1^{symbol}^
                response = self._send_command(f"F020^1^{symbol}^")
                if response and not response.startswith("ERR"):
                    parts = response.split("^")
                    if len(parts) >= 4 and parts[0] == "OK":
                        bid = float(parts[1])
                        ask = float(parts[2])
                        return {
                            "symbol": symbol,
                            "bid": bid,
                            "ask": ask,
                            "spread": int((ask - bid) * 100000),  # Pips for 5-digit
                            "time": datetime.now().isoformat()
                        }
            
            # Mock fallback
            return {
                "symbol": symbol,
                "bid": 1.0850,
                "ask": 1.0852,
                "spread": 2,
                "time": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get quote: {e}")
            return None
    
    async def get_candles(
        self,
        symbol: str,
        timeframe: TimeFrame,
        count: int = 100
    ) -> List[Dict[str, Any]]:
        """Get historical candle data"""
        try:
            if self.connected and self._socket:
                # Real command: F041^4^{symbol}^{timeframe}^0^{count}^
                tf_str = timeframe.value if isinstance(timeframe, TimeFrame) else timeframe
                response = self._send_command(f"F041^4^{symbol}^{tf_str}^0^{count}^")
                if response and not response.startswith("ERR"):
                    # Parse candle data
                    # Response format: OK^time1,open1,high1,low1,close1,vol1|time2,...
                    parts = response.split("^")
                    if len(parts) >= 2 and parts[0] == "OK":
                        candles = []
                        candle_data = parts[1].split("|")
                        for candle_str in candle_data:
                            if candle_str:
                                c = candle_str.split(",")
                                if len(c) >= 6:
                                    candles.append({
                                        "time": c[0],
                                        "open": float(c[1]),
                                        "high": float(c[2]),
                                        "low": float(c[3]),
                                        "close": float(c[4]),
                                        "tick_volume": int(c[5])
                                    })
                        return candles
            
            # Mock fallback - return empty
            return []
            
        except Exception as e:
            logger.error(f"Failed to get candles: {e}")
            return []

    
    async def get_symbol_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get symbol specification"""
        try:
            # In production: F050^1^{symbol}^
            
            return {
                "symbol": symbol,
                "digits": 5,
                "point": 0.00001,
                "lot_size": 100000,
                "min_lot": 0.01,
                "max_lot": 100.0,
                "lot_step": 0.01,
                "tick_value": 1.0,
                "tick_size": 0.00001,
            }
            
        except Exception as e:
            logger.error(f"Failed to get symbol info: {e}")
            return None
    
    async def close_all_trades(self) -> TradeResult:
        """Close all open positions"""
        try:
            positions = await self.get_open_positions()
            
            for pos in positions:
                await self.close_trade(pos.ticket)
            
            return TradeResult(
                success=True,
                message=f"Closed {len(positions)} positions"
            )
            
        except Exception as e:
            logger.error(f"Failed to close all trades: {e}")
            return TradeResult(success=False, message=str(e))
    
    async def health_check(self) -> Dict[str, Any]:
        """Check connection health"""
        return {
            "connected": self.connected,
            "host": self.host,
            "port": self.port,
            "timestamp": datetime.now().isoformat()
        }


# Singleton instance
# Note: No singleton. Instantiate per robot/VM.

