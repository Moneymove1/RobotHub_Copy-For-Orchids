"""
MetaAPI Cloud Provider Implementation
Implements MT5ProviderInterface using MetaAPI cloud service.
"""
import os
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
import asyncio

from .mt5_provider_interface import (
    MT5ProviderInterface,
    AccountInfo,
    Position,
    Order,
    TradeResult,
    SymbolInfo,
    OrderType,
    PositionType,
    ConnectionStatus
)

logger = logging.getLogger(__name__)


class MetaAPIProvider(MT5ProviderInterface):
    """
    MetaAPI Cloud implementation of MT5 trading provider.
    Uses MetaAPI's cloud-based MT5 connection service.
    
    Docs: https://metaapi.cloud/docs
    """
    
    def __init__(self, api_token: Optional[str] = None):
        """
        Initialize MetaAPI provider.
        
        Args:
            api_token: MetaAPI token. If not provided, uses METAAPI_TOKEN env var.
        """
        self.api_token = api_token or os.getenv('METAAPI_TOKEN')
        if not self.api_token:
            raise ValueError("MetaAPI token not provided. Set METAAPI_TOKEN environment variable.")
        
        self._api = None
        self._account = None
        self._connection = None
        self._connection_status = ConnectionStatus.DISCONNECTED
        self._quote_subscriptions: Dict[str, callable] = {}
    
    async def _init_api(self):
        """Initialize MetaAPI SDK"""
        if self._api is None:
            try:
                from metaapi_cloud_sdk import MetaApi
                self._api = MetaApi(self.api_token)
            except ImportError:
                raise ImportError("metaapi-cloud-sdk not installed. Run: pip install metaapi-cloud-sdk")
    
    async def connect(self, credentials: Dict[str, Any]) -> bool:
        """
        Connect to MT5 account via MetaAPI.
        
        Args:
            credentials: Dict with keys:
                - account_id: MetaAPI account ID (if already provisioned)
                - login: MT5 login number (for new account)
                - password: MT5 password (for new account)
                - server: MT5 server name (for new account)
        """
        try:
            await self._init_api()
            self._connection_status = ConnectionStatus.CONNECTING
            
            account_id = credentials.get('account_id')
            
            if account_id:
                # Use existing MetaAPI account
                self._account = await self._api.metatrader_account_api.get_account(account_id)
            else:
                # Create new account in MetaAPI (or get existing by login)
                accounts = await self._api.metatrader_account_api.get_accounts()
                login = str(credentials.get('login', ''))
                server = credentials.get('server', '')
                
                # Find existing account
                for acc in accounts:
                    if acc.login == login and acc.server == server:
                        self._account = acc
                        break
                
                if not self._account:
                    # Provision new account
                    self._account = await self._api.metatrader_account_api.create_account({
                        'name': f"Account {login}",
                        'type': 'cloud',
                        'login': login,
                        'password': credentials.get('password'),
                        'server': server,
                        'platform': 'mt5',
                        'magic': 0
                    })
            
            # Deploy and wait for connection
            if self._account.state != 'DEPLOYED':
                await self._account.deploy()
            
            await self._account.wait_connected()
            
            # Get streaming connection
            self._connection = self._account.get_streaming_connection()
            await self._connection.connect()
            await self._connection.wait_synchronized()
            
            self._connection_status = ConnectionStatus.CONNECTED
            logger.info(f"Connected to MetaAPI account {self._account.id}")
            return True
            
        except Exception as e:
            logger.error(f"MetaAPI connection error: {e}")
            self._connection_status = ConnectionStatus.ERROR
            raise
    
    async def disconnect(self) -> bool:
        """Disconnect from MetaAPI account"""
        try:
            if self._connection:
                await self._connection.close()
            self._connection_status = ConnectionStatus.DISCONNECTED
            logger.info("Disconnected from MetaAPI")
            return True
        except Exception as e:
            logger.error(f"Disconnect error: {e}")
            return False
    
    async def get_connection_status(self) -> ConnectionStatus:
        """Get current connection status"""
        if self._connection and self._connection.synchronized:
            return ConnectionStatus.CONNECTED
        return self._connection_status
    
    async def get_account_info(self) -> AccountInfo:
        """Get account information from MetaAPI"""
        if not self._connection:
            raise RuntimeError("Not connected to MetaAPI")
        
        info = self._connection.terminal_state.account_information
        return AccountInfo(
            account_id=self._account.id,
            broker=info.get('broker', ''),
            balance=info.get('balance', 0),
            equity=info.get('equity', 0),
            margin=info.get('margin', 0),
            free_margin=info.get('freeMargin', 0),
            margin_level=info.get('marginLevel'),
            leverage=info.get('leverage', 100),
            currency=info.get('currency', 'USD'),
            name=info.get('name', ''),
            server=info.get('server', ''),
            connected=self._connection.synchronized
        )
    
    async def get_positions(self, symbol: Optional[str] = None) -> List[Position]:
        """Get open positions"""
        if not self._connection:
            raise RuntimeError("Not connected to MetaAPI")
        
        positions = self._connection.terminal_state.positions
        result = []
        
        for pos in positions:
            if symbol and pos.get('symbol') != symbol:
                continue
            
            result.append(Position(
                ticket=pos.get('id'),
                symbol=pos.get('symbol'),
                type=PositionType.LONG if pos.get('type') == 'POSITION_TYPE_BUY' else PositionType.SHORT,
                volume=pos.get('volume', 0),
                open_price=pos.get('openPrice', 0),
                current_price=pos.get('currentPrice', 0),
                stop_loss=pos.get('stopLoss'),
                take_profit=pos.get('takeProfit'),
                swap=pos.get('swap', 0),
                profit=pos.get('profit', 0),
                open_time=datetime.fromisoformat(pos.get('time', datetime.now().isoformat())),
                magic_number=pos.get('magic', 0),
                comment=pos.get('comment', '')
            ))
        
        return result
    
    async def get_orders(self, symbol: Optional[str] = None) -> List[Order]:
        """Get pending orders"""
        if not self._connection:
            raise RuntimeError("Not connected to MetaAPI")
        
        orders = self._connection.terminal_state.orders
        result = []
        
        type_map = {
            'ORDER_TYPE_BUY_LIMIT': OrderType.BUY_LIMIT,
            'ORDER_TYPE_SELL_LIMIT': OrderType.SELL_LIMIT,
            'ORDER_TYPE_BUY_STOP': OrderType.BUY_STOP,
            'ORDER_TYPE_SELL_STOP': OrderType.SELL_STOP,
        }
        
        for order in orders:
            if symbol and order.get('symbol') != symbol:
                continue
            
            result.append(Order(
                ticket=order.get('id'),
                symbol=order.get('symbol'),
                type=type_map.get(order.get('type'), OrderType.BUY_LIMIT),
                volume=order.get('volume', 0),
                price=order.get('openPrice', 0),
                stop_loss=order.get('stopLoss'),
                take_profit=order.get('takeProfit'),
                expiration=None,
                magic_number=order.get('magic', 0),
                comment=order.get('comment', '')
            ))
        
        return result
    
    async def get_symbol_info(self, symbol: str) -> SymbolInfo:
        """Get symbol information"""
        if not self._connection:
            raise RuntimeError("Not connected to MetaAPI")
        
        spec = await self._account.get_symbol_specification(symbol)
        price = await self._account.get_symbol_price(symbol)
        
        return SymbolInfo(
            symbol=symbol,
            description=spec.get('description', ''),
            point=spec.get('point', 0.00001),
            digits=spec.get('digits', 5),
            spread=price.get('ask', 0) - price.get('bid', 0),
            trade_mode=spec.get('tradeMode', 'SYMBOL_TRADE_MODE_FULL'),
            min_volume=spec.get('minVolume', 0.01),
            max_volume=spec.get('maxVolume', 100),
            volume_step=spec.get('volumeStep', 0.01),
            bid=price.get('bid', 0),
            ask=price.get('ask', 0)
        )
    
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
        """Place a new order via MetaAPI"""
        if not self._connection:
            raise RuntimeError("Not connected to MetaAPI")
        
        try:
            trade_options = {
                'symbol': symbol,
                'volume': volume,
                'stopLoss': stop_loss,
                'takeProfit': take_profit,
                'comment': comment,
            }
            
            if order_type == OrderType.BUY:
                result = await self._connection.create_market_buy_order(**trade_options)
            elif order_type == OrderType.SELL:
                result = await self._connection.create_market_sell_order(**trade_options)
            elif order_type == OrderType.BUY_LIMIT:
                trade_options['openPrice'] = price
                result = await self._connection.create_limit_buy_order(**trade_options)
            elif order_type == OrderType.SELL_LIMIT:
                trade_options['openPrice'] = price
                result = await self._connection.create_limit_sell_order(**trade_options)
            elif order_type == OrderType.BUY_STOP:
                trade_options['openPrice'] = price
                result = await self._connection.create_stop_buy_order(**trade_options)
            elif order_type == OrderType.SELL_STOP:
                trade_options['openPrice'] = price
                result = await self._connection.create_stop_sell_order(**trade_options)
            
            return TradeResult(
                success=result.get('numericCode') == 10009,
                ticket=result.get('orderId') or result.get('positionId'),
                message=result.get('message', 'Order placed'),
                retcode=result.get('numericCode', 0),
                request_id=result.get('requestId')
            )
            
        except Exception as e:
            logger.error(f"Order placement error: {e}")
            return TradeResult(
                success=False,
                ticket=None,
                message=str(e),
                retcode=-1,
                request_id=None
            )
    
    async def modify_position(
        self,
        ticket: int,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> TradeResult:
        """Modify position SL/TP"""
        if not self._connection:
            raise RuntimeError("Not connected to MetaAPI")
        
        try:
            result = await self._connection.modify_position(
                str(ticket),
                stopLoss=stop_loss,
                takeProfit=take_profit
            )
            
            return TradeResult(
                success=result.get('numericCode') == 10009,
                ticket=ticket,
                message=result.get('message', 'Position modified'),
                retcode=result.get('numericCode', 0),
                request_id=result.get('requestId')
            )
        except Exception as e:
            return TradeResult(success=False, ticket=None, message=str(e), retcode=-1, request_id=None)
    
    async def close_position(
        self,
        ticket: int,
        volume: Optional[float] = None
    ) -> TradeResult:
        """Close position"""
        if not self._connection:
            raise RuntimeError("Not connected to MetaAPI")
        
        try:
            if volume:
                result = await self._connection.close_position_partially(str(ticket), volume)
            else:
                result = await self._connection.close_position(str(ticket))
            
            return TradeResult(
                success=result.get('numericCode') == 10009,
                ticket=ticket,
                message=result.get('message', 'Position closed'),
                retcode=result.get('numericCode', 0),
                request_id=result.get('requestId')
            )
        except Exception as e:
            return TradeResult(success=False, ticket=None, message=str(e), retcode=-1, request_id=None)
    
    async def cancel_order(self, ticket: int) -> TradeResult:
        """Cancel pending order"""
        if not self._connection:
            raise RuntimeError("Not connected to MetaAPI")
        
        try:
            result = await self._connection.cancel_order(str(ticket))
            
            return TradeResult(
                success=result.get('numericCode') == 10009,
                ticket=ticket,
                message=result.get('message', 'Order cancelled'),
                retcode=result.get('numericCode', 0),
                request_id=result.get('requestId')
            )
        except Exception as e:
            return TradeResult(success=False, ticket=None, message=str(e), retcode=-1, request_id=None)
    
    async def get_candles(
        self,
        symbol: str,
        timeframe: str,
        count: int = 100
    ) -> List[Dict[str, Any]]:
        """Get historical candle data"""
        if not self._account:
            raise RuntimeError("Not connected to MetaAPI")
        
        try:
            timeframe_map = {
                'M1': '1m', 'M5': '5m', 'M15': '15m', 'M30': '30m',
                'H1': '1h', 'H4': '4h', 'D1': '1d', 'W1': '1w', 'MN1': '1mn'
            }
            
            tf = timeframe_map.get(timeframe, timeframe)
            candles = await self._account.get_historical_candles(symbol, tf, limit=count)
            
            return [
                {
                    'time': c.get('time'),
                    'open': c.get('open'),
                    'high': c.get('high'),
                    'low': c.get('low'),
                    'close': c.get('close'),
                    'volume': c.get('tickVolume', 0)
                }
                for c in candles
            ]
        except Exception as e:
            logger.error(f"Error fetching candles: {e}")
            return []
    
    async def subscribe_quotes(
        self,
        symbols: List[str],
        callback: callable
    ) -> bool:
        """Subscribe to real-time quotes"""
        if not self._connection:
            raise RuntimeError("Not connected to MetaAPI")
        
        try:
            for symbol in symbols:
                self._quote_subscriptions[symbol] = callback
                await self._connection.subscribe_to_market_data(symbol)
            
            # Set up quote listener
            # Note: Implementation depends on MetaAPI SDK version
            return True
        except Exception as e:
            logger.error(f"Quote subscription error: {e}")
            return False
    
    async def unsubscribe_quotes(self, symbols: List[str]) -> bool:
        """Unsubscribe from quotes"""
        try:
            for symbol in symbols:
                if symbol in self._quote_subscriptions:
                    del self._quote_subscriptions[symbol]
            return True
        except Exception as e:
            logger.error(f"Unsubscribe error: {e}")
            return False
