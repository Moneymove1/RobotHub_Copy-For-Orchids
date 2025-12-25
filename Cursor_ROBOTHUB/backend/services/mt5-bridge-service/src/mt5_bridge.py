"""
MT5 Bridge Service
MetaTrader 5 API Integration
"""
import MetaTrader5 as mt5
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from shared.encryption import EncryptionService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MT5Bridge:
    """Bridge service for MetaTrader 5 integration"""
    
    def __init__(self, db_session: AsyncSession, encryption_service: EncryptionService):
        self.db_session = db_session
        self.encryption = encryption_service
        self.connections: Dict[str, Dict] = {}
        self.mt5_initialized = False
    
    async def initialize_mt5(self) -> bool:
        """Initialize MT5 terminal"""
        try:
            if not mt5.initialize():
                error = mt5.last_error()
                logger.error(f"MT5 initialization failed: {error}")
                return False
            
            self.mt5_initialized = True
            logger.info("MT5 initialized successfully")
            return True
        except Exception as e:
            logger.error(f"MT5 initialization error: {e}")
            return False
    
    async def connect_account(self, user_id: str, account_id: str) -> Dict:
        """
        Connect to MT5 account
        
        Args:
            user_id: User ID
            account_id: Trading account ID
            
        Returns:
            Connection result with account info
        """
        try:
            # Get account credentials from database
            query = text("""
                SELECT account_number, credentials_encrypted, server, account_type
                FROM trading_accounts
                WHERE id = :account_id AND user_id = :user_id
            """)
            
            result = await self.db_session.execute(query, {
                'account_id': account_id,
                'user_id': user_id
            })
            account = result.fetchone()
            
            if not account:
                return {'success': False, 'error': 'Account not found'}
            
            # Decrypt credentials
            try:
                credentials = self.encryption.decrypt_dict(account.credentials_encrypted)
            except Exception as e:
                logger.error(f"Failed to decrypt credentials: {e}")
                return {'success': False, 'error': 'Failed to decrypt credentials'}
            
            password = credentials.get('password')
            account_number = account.account_number
            
            # Initialize MT5 if not already done
            if not self.mt5_initialized:
                if not await self.initialize_mt5():
                    return {'success': False, 'error': 'MT5 initialization failed'}
            
            # Login to account
            authorized = mt5.login(
                login=int(account_number),
                password=password,
                server=account.server
            )
            
            if not authorized:
                error = mt5.last_error()
                logger.error(f"MT5 login failed: {error}")
                return {'success': False, 'error': f'Login failed: {error.description}'}
            
            # Get account info
            account_info = mt5.account_info()
            terminal_info = mt5.terminal_info()
            
            # Store connection
            connection_id = f"{user_id}_{account_id}"
            self.connections[connection_id] = {
                'user_id': user_id,
                'account_id': account_id,
                'account_number': account_number,
                'server': account.server,
                'connected_at': datetime.utcnow(),
                'last_heartbeat': datetime.utcnow(),
                'status': 'connected'
            }
            
            # Update database
            await self._update_connection_status(account_id, 'connected')
            
            # Start monitoring
            asyncio.create_task(self._monitor_connection(connection_id))
            
            return {
                'success': True,
                'connection_id': connection_id,
                'account_info': {
                    'balance': account_info.balance,
                    'equity': account_info.equity,
                    'margin': account_info.margin,
                    'free_margin': account_info.margin_free,
                    'margin_level': account_info.margin_level,
                    'leverage': account_info.leverage,
                    'currency': account_info.currency,
                    'name': account_info.name,
                    'server': account_info.server
                },
                'terminal_info': {
                    'version': terminal_info.version,
                    'build': terminal_info.build,
                    'connected': terminal_info.connected,
                    'trade_allowed': terminal_info.trade_allowed,
                    'trade_mode': terminal_info.trade_mode
                }
            }
            
        except Exception as e:
            logger.error(f"MT5 connection error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def disconnect_account(self, connection_id: str) -> Dict:
        """Disconnect from MT5 account"""
        try:
            if connection_id in self.connections:
                connection = self.connections[connection_id]
                await self._update_connection_status(connection['account_id'], 'disconnected')
                del self.connections[connection_id]
            
            mt5.shutdown()
            self.mt5_initialized = False
            
            return {'success': True, 'message': 'Disconnected'}
        except Exception as e:
            logger.error(f"Disconnect error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def execute_trade(self, connection_id: str, trade_request: Dict) -> Dict:
        """
        Execute a trade order
        
        Args:
            connection_id: Connection ID
            trade_request: Trade request with symbol, type, volume, etc.
            
        Returns:
            Trade execution result
        """
        try:
            if connection_id not in self.connections:
                return {'success': False, 'error': 'Not connected'}
            
            symbol = trade_request['symbol']
            order_type = trade_request['type']  # ORDER_TYPE_BUY or ORDER_TYPE_SELL
            volume = trade_request['volume']
            deviation = trade_request.get('deviation', 10)
            magic = trade_request.get('magic', 234000)
            comment = trade_request.get('comment', '')
            
            # Get symbol info
            symbol_info = mt5.symbol_info(symbol)
            if not symbol_info:
                return {'success': False, 'error': f'Symbol {symbol} not found'}
            
            # Get current price
            tick = mt5.symbol_info_tick(symbol)
            if not tick:
                return {'success': False, 'error': f'Failed to get tick for {symbol}'}
            
            # Prepare request
            if order_type == mt5.ORDER_TYPE_BUY:
                price = tick.ask
                type_filling = mt5.ORDER_FILLING_IOC
            else:
                price = tick.bid
                type_filling = mt5.ORDER_FILLING_IOC
            
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": volume,
                "type": order_type,
                "price": price,
                "deviation": deviation,
                "magic": magic,
                "comment": comment,
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": type_filling,
            }
            
            # Add SL/TP if provided
            if 'sl' in trade_request:
                request['sl'] = trade_request['sl']
            if 'tp' in trade_request:
                request['tp'] = trade_request['tp']
            
            # Send order
            result = mt5.order_send(request)
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                return {
                    'success': False,
                    'error': result.comment,
                    'retcode': result.retcode
                }
            
            return {
                'success': True,
                'order': result.order,
                'deal': result.deal,
                'volume': result.volume,
                'price': result.price,
                'comment': result.comment,
                'request_id': result.request_id,
                'retcode': result.retcode
            }
            
        except Exception as e:
            logger.error(f"Trade execution error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_positions(self, connection_id: str, symbol: str = None) -> List[Dict]:
        """Get open positions"""
        try:
            if connection_id not in self.connections:
                return []
            
            if symbol:
                positions = mt5.positions_get(symbol=symbol)
            else:
                positions = mt5.positions_get()
            
            if positions is None:
                return []
            
            result = []
            for position in positions:
                result.append({
                    'ticket': position.ticket,
                    'symbol': position.symbol,
                    'type': 'buy' if position.type == 0 else 'sell',
                    'volume': position.volume,
                    'price_open': position.price_open,
                    'price_current': position.price_current,
                    'sl': position.sl,
                    'tp': position.tp,
                    'profit': position.profit,
                    'swap': position.swap,
                    'commission': position.commission,
                    'time': position.time,
                    'magic': position.magic,
                    'comment': position.comment
                })
            
            return result
            
        except Exception as e:
            logger.error(f"Get positions error: {e}")
            return []
    
    async def close_position(self, connection_id: str, ticket: int) -> Dict:
        """Close a position by ticket"""
        try:
            if connection_id not in self.connections:
                return {'success': False, 'error': 'Not connected'}
            
            # Get position
            position = mt5.positions_get(ticket=ticket)
            if not position:
                return {'success': False, 'error': 'Position not found'}
            
            position = position[0]
            
            # Prepare close request
            tick = mt5.symbol_info_tick(position.symbol)
            if not tick:
                return {'success': False, 'error': 'Failed to get tick'}
            
            # Opposite order type
            order_type = mt5.ORDER_TYPE_SELL if position.type == 0 else mt5.ORDER_TYPE_BUY
            price = tick.bid if order_type == mt5.ORDER_TYPE_SELL else tick.ask
            
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": position.symbol,
                "volume": position.volume,
                "type": order_type,
                "position": ticket,
                "price": price,
                "deviation": 10,
                "magic": position.magic,
                "comment": "Close position",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            result = mt5.order_send(request)
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                return {
                    'success': False,
                    'error': result.comment,
                    'retcode': result.retcode
                }
            
            return {
                'success': True,
                'order': result.order,
                'deal': result.deal,
                'volume': result.volume,
                'price': result.price
            }
            
        except Exception as e:
            logger.error(f"Close position error: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_account_info(self, connection_id: str) -> Optional[Dict]:
        """Get account information"""
        try:
            if connection_id not in self.connections:
                return None
            
            account_info = mt5.account_info()
            if not account_info:
                return None
            
            return {
                'balance': account_info.balance,
                'equity': account_info.equity,
                'margin': account_info.margin,
                'free_margin': account_info.margin_free,
                'margin_level': account_info.margin_level,
                'leverage': account_info.leverage,
                'currency': account_info.currency,
                'name': account_info.name,
                'server': account_info.server,
                'profit': account_info.profit,
                'company': account_info.company
            }
        except Exception as e:
            logger.error(f"Get account info error: {e}")
            return None
    
    async def _update_connection_status(self, account_id: str, status: str):
        """Update connection status in database"""
        try:
            query = text("""
                UPDATE trading_accounts
                SET connection_status = :status, last_sync = NOW()
                WHERE id = :account_id
            """)
            await self.db_session.execute(query, {
                'status': status,
                'account_id': account_id
            })
            await self.db_session.commit()
        except Exception as e:
            logger.error(f"Update connection status error: {e}")
    
    async def _monitor_connection(self, connection_id: str):
        """Monitor connection health"""
        while connection_id in self.connections:
            try:
                # Check if MT5 is still connected
                terminal_info = mt5.terminal_info()
                if not terminal_info.connected:
                    logger.warning(f"MT5 disconnected for {connection_id}")
                    connection = self.connections[connection_id]
                    await self._update_connection_status(connection['account_id'], 'disconnected')
                    break
                
                # Update heartbeat
                self.connections[connection_id]['last_heartbeat'] = datetime.utcnow()
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Connection monitor error: {e}")
                await asyncio.sleep(60)

