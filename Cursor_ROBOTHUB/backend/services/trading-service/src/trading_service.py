"""
Trading Service - Trade Management
Handles trade operations, statistics, and history
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from enum import Enum

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TradeStatus(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
    CANCELED = "canceled"
    PENDING = "pending"


class TradeDirection(str, Enum):
    BUY = "buy"
    SELL = "sell"


class TradeType(str, Enum):
    MANUAL = "manual"
    ROBOT = "robot"
    SIGNAL = "signal"
    COPY = "copy"


class TradingService:
    """Service for managing trades"""
    
    def __init__(self, db_session: AsyncSession, redis_client=None):
        self.db_session = db_session
        self.redis_client = redis_client
    
    async def _invalidate_user_stats_cache(self, user_id: str):
        """Invalidate cached statistics for a user"""
        if self.redis_client:
            try:
                await self.redis_client.delete(f"user_stats:{user_id}:*")
            except Exception:
                pass
    
    async def create_trade(self, trade_data: Dict) -> Dict:
        """Create a new trade"""
        try:
            query = text("""
                INSERT INTO trades (
                    user_id, robot_id, symbol, direction, trade_type,
                    entry_price, volume, take_profit, stop_loss,
                    status, entry_time, created_at
                ) VALUES (
                    :user_id, :robot_id, :symbol, :direction, :trade_type,
                    :entry_price, :volume, :take_profit, :stop_loss,
                    'open', :entry_time, NOW()
                )
                RETURNING id, entry_time
            """)
            
            result = await self.db_session.execute(query, {
                'user_id': trade_data['user_id'],
                'robot_id': trade_data.get('robot_id'),
                'symbol': trade_data['symbol'],
                'direction': trade_data['direction'],
                'trade_type': trade_data.get('trade_type', 'manual'),
                'entry_price': trade_data['entry_price'],
                'volume': trade_data['volume'],
                'take_profit': trade_data.get('take_profit'),
                'stop_loss': trade_data.get('stop_loss'),
                'entry_time': trade_data.get('entry_time', datetime.utcnow())
            })
            
            row = result.fetchone()
            await self.db_session.commit()
            
            # Publish trade update event to Redis
            if self.redis_client:
                import sys
                from pathlib import Path
                sys.path.insert(0, str(Path(__file__).parent.parent.parent))
                try:
                    from channels import get_trade_channel
                    import json
                    await self.redis_client.publish(
                        get_trade_channel(trade_data['user_id']),
                        json.dumps({
                            'type': 'trade_created',
                            'trade_id': str(row.id),
                            'user_id': trade_data['user_id'],
                            'symbol': trade_data['symbol'],
                            'direction': trade_data['direction'],
                        })
                    )
                except Exception as e:
                    logger.warning(f"Failed to publish trade event: {e}")
            
            # Invalidate stats cache
            await self._invalidate_user_stats_cache(trade_data['user_id'])
            
            return {
                'success': True,
                'trade_id': str(row.id),
                'entry_time': row.entry_time.isoformat() if row.entry_time else None
            }
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Error creating trade: {e}")
            return {'success': False, 'error': str(e)}
    
    async def update_trade(self, trade_id: str, update_data: Dict) -> Dict:
        """Update a trade (close, modify, etc.)"""
        try:
            allowed_fields = ['exit_price', 'exit_time', 'pnl', 'pnl_percentage', 'status', 'take_profit', 'stop_loss']
            update_fields = []
            values = {'trade_id': trade_id}
            
            for field in allowed_fields:
                if field in update_data:
                    update_fields.append(f"{field} = :{field}")
                    values[field] = update_data[field]
            
            if not update_fields:
                return {'success': False, 'error': 'No valid fields to update'}
            
            query = text(f"""
                UPDATE trades
                SET {', '.join(update_fields)}, updated_at = NOW()
                WHERE id = :trade_id
            """)
            
            await self.db_session.execute(query, values)
            await self.db_session.commit()
            
            return {'success': True, 'message': 'Trade updated'}
            
        except Exception as e:
            await self.db_session.rollback()
            logger.error(f"Error updating trade: {e}")
            return {'success': False, 'error': str(e)}
    
    async def close_trade(self, trade_id: str, exit_price: float, exit_time: datetime = None) -> Dict:
        """Close a trade"""
        try:
            # Get trade to calculate P&L
            trade = await self.get_trade(trade_id)
            if not trade:
                return {'success': False, 'error': 'Trade not found'}
            
            # Calculate P&L
            entry_price = trade['entry_price']
            direction = trade['direction']
            volume = trade['volume']
            
            if direction == 'buy':
                pnl = (exit_price - entry_price) * volume
            else:
                pnl = (entry_price - exit_price) * volume
            
            pnl_percentage = (pnl / (entry_price * volume)) * 100 if entry_price * volume > 0 else 0
            
            # Update trade
            result = await self.update_trade(trade_id, {
                'exit_price': exit_price,
                'exit_time': exit_time or datetime.utcnow(),
                'pnl': pnl,
                'pnl_percentage': pnl_percentage,
                'status': 'closed'
            })
            
            # Invalidate stats cache
            if result.get('success'):
                await self._invalidate_user_stats_cache(trade['user_id'])
            
            return result
            
        except Exception as e:
            logger.error(f"Error closing trade: {e}")
            return {'success': False, 'error': str(e)}
    
    async def get_trade(self, trade_id: str) -> Optional[Dict]:
        """Get a trade by ID"""
        try:
            query = text("""
                SELECT * FROM trades WHERE id = :trade_id
            """)
            result = await self.db_session.execute(query, {'trade_id': trade_id})
            row = result.fetchone()
            
            if row:
                return {
                    'id': str(row.id),
                    'user_id': str(row.user_id),
                    'robot_id': str(row.robot_id) if row.robot_id else None,
                    'symbol': row.symbol,
                    'direction': row.direction,
                    'trade_type': row.trade_type,
                    'entry_price': float(row.entry_price),
                    'exit_price': float(row.exit_price) if row.exit_price else None,
                    'volume': float(row.volume),
                    'take_profit': float(row.take_profit) if row.take_profit else None,
                    'stop_loss': float(row.stop_loss) if row.stop_loss else None,
                    'pnl': float(row.pnl) if row.pnl else None,
                    'pnl_percentage': float(row.pnl_percentage) if row.pnl_percentage else None,
                    'status': row.status,
                    'entry_time': row.entry_time.isoformat() if row.entry_time else None,
                    'exit_time': row.exit_time.isoformat() if row.exit_time else None,
                }
            return None
            
        except Exception as e:
            logger.error(f"Error getting trade: {e}")
            return None
    
    async def get_user_trades(self, user_id: str, filters: Dict = None) -> List[Dict]:
        """Get trades for a user with optional filters"""
        try:
            filters = filters or {}
            where_clauses = ["user_id = :user_id"]
            params = {'user_id': user_id}
            
            if filters.get('symbol'):
                where_clauses.append("symbol = :symbol")
                params['symbol'] = filters['symbol']
            
            if filters.get('status'):
                where_clauses.append("status = :status")
                params['status'] = filters['status']
            
            if filters.get('trade_type'):
                where_clauses.append("trade_type = :trade_type")
                params['trade_type'] = filters['trade_type']
            
            if filters.get('from_date'):
                where_clauses.append("entry_time >= :from_date")
                params['from_date'] = filters['from_date']
            
            if filters.get('to_date'):
                where_clauses.append("entry_time <= :to_date")
                params['to_date'] = filters['to_date']
            
            limit = filters.get('limit', 100)
            offset = filters.get('offset', 0)
            
            query = text(f"""
                SELECT * FROM trades
                WHERE {' AND '.join(where_clauses)}
                ORDER BY entry_time DESC
                LIMIT :limit OFFSET :offset
            """)
            
            params['limit'] = limit
            params['offset'] = offset
            
            result = await self.db_session.execute(query, params)
            trades = []
            
            for row in result.fetchall():
                trades.append({
                    'id': str(row.id),
                    'symbol': row.symbol,
                    'direction': row.direction,
                    'trade_type': row.trade_type,
                    'entry_price': float(row.entry_price),
                    'exit_price': float(row.exit_price) if row.exit_price else None,
                    'volume': float(row.volume),
                    'pnl': float(row.pnl) if row.pnl else None,
                    'status': row.status,
                    'entry_time': row.entry_time.isoformat() if row.entry_time else None,
                })
            
            return trades
            
        except Exception as e:
            logger.error(f"Error getting user trades: {e}")
            return []
    
    async def get_trade_statistics(self, user_id: str, period_days: int = 30) -> Dict:
        """Get trading statistics for a user"""
        try:
            from_date = datetime.utcnow() - timedelta(days=period_days)
            
            query = text("""
                SELECT 
                    COUNT(*) as total_trades,
                    COUNT(*) FILTER (WHERE status = 'closed') as closed_trades,
                    COUNT(*) FILTER (WHERE status = 'open') as open_trades,
                    SUM(pnl) FILTER (WHERE status = 'closed') as total_pnl,
                    AVG(pnl) FILTER (WHERE status = 'closed') as avg_pnl,
                    SUM(pnl) FILTER (WHERE status = 'closed' AND pnl > 0) as total_profit,
                    SUM(pnl) FILTER (WHERE status = 'closed' AND pnl < 0) as total_loss,
                    COUNT(*) FILTER (WHERE status = 'closed' AND pnl > 0) as winning_trades,
                    COUNT(*) FILTER (WHERE status = 'closed' AND pnl < 0) as losing_trades
                FROM trades
                WHERE user_id = :user_id AND entry_time >= :from_date
            """)
            
            result = await self.db_session.execute(query, {
                'user_id': user_id,
                'from_date': from_date
            })
            row = result.fetchone()
            
            total_trades = row.total_trades or 0
            closed_trades = row.closed_trades or 0
            winning_trades = row.winning_trades or 0
            
            win_rate = (winning_trades / closed_trades * 100) if closed_trades > 0 else 0
            
            return {
                'total_trades': total_trades,
                'closed_trades': closed_trades,
                'open_trades': row.open_trades or 0,
                'total_pnl': float(row.total_pnl or 0),
                'avg_pnl': float(row.avg_pnl or 0),
                'total_profit': float(row.total_profit or 0),
                'total_loss': float(row.total_loss or 0),
                'winning_trades': winning_trades,
                'losing_trades': row.losing_trades or 0,
                'win_rate': round(win_rate, 2),
                'period_days': period_days
            }
            
        except Exception as e:
            logger.error(f"Error getting trade statistics: {e}")
            return {}

