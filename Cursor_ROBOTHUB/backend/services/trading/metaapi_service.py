"""
MetaAPI Service
Real MT5 connection and trading via MetaAPI Cloud
"""
import asyncio
import logging
from typing import Optional, Dict, List, Any
from datetime import datetime
from metaapi_cloud_sdk import MetaApi
from app.core.config import settings

logger = logging.getLogger(__name__)


class MetaApiService:
    """Service for connecting to MT5 via MetaAPI Cloud"""
    
    def __init__(self):
        self.token = getattr(settings, 'METAAPI_API_TOKEN', None)
        self.metaapi = None
        
        if self.token:
            self.metaapi = MetaApi(self.token)
            logger.info("✅ MetaAPI initialized")
        else:
            logger.warning("⚠️ METAAPI_API_TOKEN not configured")
    
    async def create_account(
        self,
        name: str,
        login: str,
        password: str,
        server: str,
        platform: str = "mt5",
        account_type: str = "cloud"
    ) -> Optional[str]:
        """
        Create a MetaAPI account
        
        Args:
            name: Account name
            login: MT5 login
            password: MT5 password
            server: MT5 server
            platform: mt4 or mt5
            account_type: cloud or self-hosted
        
        Returns:
            MetaAPI account ID or None
        """
        if not self.metaapi:
            logger.error("MetaAPI not initialized")
            return None
        
        try:
            account = await self.metaapi.metatrader_account_api.create_account({
                'name': name,
                'type': account_type,
                'login': login,
                'password': password,
                'server': server,
                'platform': platform,
                'magic': 123456,
                'application': 'RobotTraderHub',
                'tags': ['trading-robot']
            })
            
            logger.info(f"✅ MetaAPI account created: {account.id}")
            return account.id
            
        except Exception as e:
            logger.error(f"Failed to create MetaAPI account: {e}")
            return None
    
    async def get_account(self, account_id: str):
        """Get MetaAPI account by ID"""
        if not self.metaapi:
            return None
        
        try:
            account = await self.metaapi.metatrader_account_api.get_account(account_id)
            return account
        except Exception as e:
            logger.error(f"Failed to get account {account_id}: {e}")
            return None
    
    async def connect_account(self, account_id: str):
        """
        Connect to MT5 account and wait for synchronization
        
        Args:
            account_id: MetaAPI account ID
        
        Returns:
            RPC connection object or None
        """
        if not self.metaapi:
            return None
        
        try:
            account = await self.metaapi.metatrader_account_api.get_account(account_id)
            
            # Deploy account if not deployed
            if account.state != 'DEPLOYED':
                logger.info(f"Deploying account {account_id}...")
                await account.deploy()
                await account.wait_deployed()
            
            # Get RPC connection
            connection = account.get_rpc_connection()
            await connection.connect()
            await connection.wait_synchronized()
            
            logger.info(f"✅ Connected to MT5 account {account_id}")
            return connection
            
        except Exception as e:
            logger.error(f"Failed to connect to account {account_id}: {e}")
            return None
    
    async def get_account_info(self, connection) -> Optional[Dict]:
        """
        Get account information
        
        Args:
            connection: MetaAPI RPC connection
        
        Returns:
            Account info dict or None
        """
        try:
            account_info = await connection.get_account_information()
            
            return {
                'balance': account_info.get('balance', 0),
                'equity': account_info.get('equity', 0),
                'margin': account_info.get('margin', 0),
                'margin_free': account_info.get('freeMargin', 0),
                'margin_level': account_info.get('marginLevel', 0),
                'profit': account_info.get('profit', 0),
                'leverage': account_info.get('leverage', 1),
                'currency': account_info.get('currency', 'USD'),
                'name': account_info.get('name', ''),
                'server': account_info.get('server', ''),
                'trade_allowed': account_info.get('tradeAllowed', False)
            }
        except Exception as e:
            logger.error(f"Failed to get account info: {e}")
            return None
    
    async def get_positions(self, connection) -> List[Dict]:
        """
        Get open positions
        
        Args:
            connection: MetaAPI RPC connection
        
        Returns:
            List of positions
        """
        try:
            positions = await connection.get_positions()
            
            result = []
            for pos in positions:
                result.append({
                    'id': pos.get('id'),
                    'symbol': pos.get('symbol'),
                    'type': pos.get('type'),  # POSITION_TYPE_BUY or POSITION_TYPE_SELL
                    'volume': pos.get('volume'),
                    'open_price': pos.get('openPrice'),
                    'current_price': pos.get('currentPrice'),
                    'stop_loss': pos.get('stopLoss'),
                    'take_profit': pos.get('takeProfit'),
                    'profit': pos.get('profit'),
                    'swap': pos.get('swap'),
                    'commission': pos.get('commission'),
                    'magic': pos.get('magic'),
                    'comment': pos.get('comment'),
                    'time': pos.get('time')
                })
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to get positions: {e}")
            return []
    
    async def create_market_order(
        self,
        connection,
        symbol: str,
        volume: float,
        order_type: str,  # 'buy' or 'sell'
        stop_loss: float = None,
        take_profit: float = None,
        comment: str = "RobotTraderHub"
    ) -> Optional[Dict]:
        """
        Create market order
        
        Args:
            connection: MetaAPI RPC connection
            symbol: Trading symbol (e.g., 'EURUSD')
            volume: Lot size
            order_type: 'buy' or 'sell'
            stop_loss: Stop loss price
            take_profit: Take profit price
            comment: Order comment
        
        Returns:
            Trade result dict or None
        """
        try:
            action_type = 'ORDER_TYPE_BUY' if order_type.lower() == 'buy' else 'ORDER_TYPE_SELL'
            
            trade_request = {
                'actionType': action_type,
                'symbol': symbol,
                'volume': volume
            }
            
            if stop_loss:
                trade_request['stopLoss'] = stop_loss
            if take_profit:
                trade_request['takeProfit'] = take_profit
            if comment:
                trade_request['comment'] = comment
            
            result = await connection.create_market_buy_order(**trade_request)
            
            logger.info(f"✅ Order created: {symbol} {order_type} {volume} lots")
            return result
            
        except Exception as e:
            logger.error(f"Failed to create order: {e}")
            return None
    
    async def modify_position(
        self,
        connection,
        position_id: str,
        stop_loss: float = None,
        take_profit: float = None
    ) -> bool:
        """
        Modify position SL/TP
        
        Args:
            connection: MetaAPI RPC connection
            position_id: Position ID
            stop_loss: New stop loss
            take_profit: New take profit
        
        Returns:
            Success boolean
        """
        try:
            await connection.modify_position(
                position_id,
                stopLoss=stop_loss,
                takeProfit=take_profit
            )
            
            logger.info(f"✅ Position {position_id} modified")
            return True
            
        except Exception as e:
            logger.error(f"Failed to modify position: {e}")
            return False
    
    async def close_position(
        self,
        connection,
        position_id: str
    ) -> bool:
        """
        Close position
        
        Args:
            connection: MetaAPI RPC connection
            position_id: Position ID
        
        Returns:
            Success boolean
        """
        try:
            await connection.close_position(position_id)
            
            logger.info(f"✅ Position {position_id} closed")
            return True
            
        except Exception as e:
            logger.error(f"Failed to close position: {e}")
            return False
    
    async def get_symbol_price(self, connection, symbol: str) -> Optional[Dict]:
        """
        Get current symbol price
        
        Args:
            connection: MetaAPI RPC connection
            symbol: Trading symbol
        
        Returns:
            Price dict with bid/ask or None
        """
        try:
            price = await connection.get_symbol_price(symbol)
            
            return {
                'symbol': symbol,
                'bid': price.get('bid'),
                'ask': price.get('ask'),
                'time': price.get('time')
            }
        except Exception as e:
            logger.error(f"Failed to get price for {symbol}: {e}")
            return None
    
    async def test_connection(
        self,
        login: str,
        password: str,
        server: str
    ) -> Dict[str, Any]:
        """
        Test MT5 connection credentials
        
        Args:
            login: MT5 login
            password: MT5 password
            server: MT5 server
        
        Returns:
            Dict with success status and message
        """
        try:
            # Create temporary test account
            test_account_id = await self.create_account(
                name=f"Test_{login}",
                login=login,
                password=password,
                server=server
            )
            
            if not test_account_id:
                return {
                    'success': False,
                    'message': 'Failed to create test account'
                }
            
            # Try to connect
            connection = await self.connect_account(test_account_id)
            
            if not connection:
                return {
                    'success': False,
                    'message': 'Failed to connect to MT5 server'
                }
            
            # Get account info to verify
            account_info = await self.get_account_info(connection)
            
            if not account_info:
                return {
                    'success': False,
                    'message': 'Failed to retrieve account information'
                }
            
            # Delete test account
            account = await self.get_account(test_account_id)
            if account:
                await account.remove()
            
            return {
                'success': True,
                'message': 'Connection successful',
                'account_info': account_info
            }
            
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return {
                'success': False,
                'message': str(e)
            }


# Singleton instance
_metaapi_service: Optional[MetaApiService] = None


def get_metaapi_service() -> MetaApiService:
    """Get or create MetaAPI service instance"""
    global _metaapi_service
    if _metaapi_service is None:
        _metaapi_service = MetaApiService()
    return _metaapi_service
