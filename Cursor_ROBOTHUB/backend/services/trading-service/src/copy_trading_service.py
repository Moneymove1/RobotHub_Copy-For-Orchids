"""
Copy Trading Service
Handles master-follower trade copying with risk management
"""
import asyncio
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timezone
from decimal import Decimal
from dataclasses import dataclass
from enum import Enum
from shared.database import get_db_connection
from shared.redis_client import get_redis_client
from shared.logger import get_logger

logger = get_logger(__name__)


class CopyMode(str, Enum):
    """Trade copying modes"""
    PROPORTIONAL = "proportional"  # Scale lot size based on balance ratio
    FIXED_LOT = "fixed_lot"        # Use fixed lot size
    FIXED_RISK = "fixed_risk"      # Use fixed risk percentage
    MIRROR = "mirror"              # Exact same lot size


@dataclass
class TradeSignal:
    """Trade signal from master account"""
    id: str
    master_id: str
    symbol: str
    action: str  # 'open', 'close', 'modify'
    direction: str  # 'buy', 'sell'
    lot_size: float
    open_price: float
    stop_loss: Optional[float]
    take_profit: Optional[float]
    ticket: int
    timestamp: datetime


@dataclass
class CopySettings:
    """Follower copy settings"""
    follower_id: str
    master_id: str
    copy_mode: CopyMode
    risk_multiplier: float
    max_lot_size: float
    min_lot_size: float
    max_drawdown_percent: float
    copy_stop_loss: bool
    copy_take_profit: bool
    reverse_trades: bool
    symbols_whitelist: Optional[List[str]]
    symbols_blacklist: Optional[List[str]]
    is_active: bool


class CopyTradingService:
    """Service for managing copy trading relationships"""
    
    def __init__(self):
        self.redis = get_redis_client()
    
    # =====================
    # Master Management
    # =====================
    
    async def register_as_master(
        self,
        user_id: str,
        display_name: str,
        description: str,
        min_investment: float = 100.0,
        profit_share_percent: float = 20.0,
    ) -> dict:
        """Register user as a master trader"""
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Check if already a master
                cur.execute("""
                    SELECT id FROM copy_trading_masters WHERE user_id = %s
                """, (user_id,))
                
                if cur.fetchone():
                    raise ValueError("User is already registered as master")
                
                # Create master profile
                cur.execute("""
                    INSERT INTO copy_trading_masters 
                    (user_id, display_name, description, min_investment, profit_share_percent, is_active)
                    VALUES (%s, %s, %s, %s, %s, TRUE)
                    RETURNING id, created_at
                """, (user_id, display_name, description, min_investment, profit_share_percent))
                
                result = cur.fetchone()
                conn.commit()
                
                logger.info(f"User {user_id} registered as master trader")
                
                return {
                    "master_id": result['id'],
                    "display_name": display_name,
                    "created_at": result['created_at'].isoformat()
                }
    
    async def update_master_stats(self, master_id: str, stats: dict) -> None:
        """Update master trader statistics"""
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE copy_trading_masters
                    SET 
                        total_return_percent = %s,
                        win_rate = %s,
                        total_trades = %s,
                        max_drawdown = %s,
                        sharpe_ratio = %s,
                        avg_trade_duration = %s,
                        last_trade_at = %s,
                        updated_at = NOW()
                    WHERE id = %s
                """, (
                    stats.get('total_return', 0),
                    stats.get('win_rate', 0),
                    stats.get('total_trades', 0),
                    stats.get('max_drawdown', 0),
                    stats.get('sharpe_ratio', 0),
                    stats.get('avg_trade_duration', 0),
                    stats.get('last_trade_at'),
                    master_id
                ))
                conn.commit()
    
    async def get_master_leaderboard(
        self,
        period: str = 'month',
        limit: int = 50,
        sort_by: str = 'total_return_percent'
    ) -> List[dict]:
        """Get top master traders"""
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(f"""
                    SELECT 
                        m.id,
                        m.display_name,
                        m.description,
                        m.total_return_percent,
                        m.win_rate,
                        m.total_trades,
                        m.max_drawdown,
                        m.sharpe_ratio,
                        m.follower_count,
                        m.profit_share_percent,
                        m.min_investment,
                        m.created_at,
                        u.avatar_url
                    FROM copy_trading_masters m
                    JOIN users u ON m.user_id = u.id
                    WHERE m.is_active = TRUE
                    ORDER BY {sort_by} DESC
                    LIMIT %s
                """, (limit,))
                
                return [dict(row) for row in cur.fetchall()]
    
    # =====================
    # Follower Management
    # =====================
    
    async def start_following(
        self,
        follower_id: str,
        master_id: str,
        settings: CopySettings
    ) -> dict:
        """Start following a master trader"""
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # Check if already following
                cur.execute("""
                    SELECT id FROM copy_trading_followers
                    WHERE follower_id = %s AND master_id = %s
                """, (follower_id, master_id))
                
                if cur.fetchone():
                    raise ValueError("Already following this master")
                
                # Check master exists and is active
                cur.execute("""
                    SELECT id, min_investment FROM copy_trading_masters
                    WHERE id = %s AND is_active = TRUE
                """, (master_id,))
                
                master = cur.fetchone()
                if not master:
                    raise ValueError("Master not found or not active")
                
                # Create follower relationship
                cur.execute("""
                    INSERT INTO copy_trading_followers 
                    (follower_id, master_id, copy_mode, risk_multiplier, 
                     max_lot_size, min_lot_size, max_drawdown_percent,
                     copy_stop_loss, copy_take_profit, reverse_trades,
                     symbols_whitelist, symbols_blacklist, is_active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE)
                    RETURNING id, created_at
                """, (
                    follower_id, master_id, settings.copy_mode.value,
                    settings.risk_multiplier, settings.max_lot_size,
                    settings.min_lot_size, settings.max_drawdown_percent,
                    settings.copy_stop_loss, settings.copy_take_profit,
                    settings.reverse_trades, settings.symbols_whitelist,
                    settings.symbols_blacklist
                ))
                
                result = cur.fetchone()
                
                # Update master follower count
                cur.execute("""
                    UPDATE copy_trading_masters
                    SET follower_count = follower_count + 1
                    WHERE id = %s
                """, (master_id,))
                
                conn.commit()
                
                logger.info(f"User {follower_id} started following master {master_id}")
                
                return {
                    "subscription_id": result['id'],
                    "master_id": master_id,
                    "started_at": result['created_at'].isoformat()
                }
    
    async def stop_following(self, follower_id: str, master_id: str) -> None:
        """Stop following a master trader"""
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE copy_trading_followers
                    SET is_active = FALSE, ended_at = NOW()
                    WHERE follower_id = %s AND master_id = %s AND is_active = TRUE
                """, (follower_id, master_id))
                
                if cur.rowcount > 0:
                    cur.execute("""
                        UPDATE copy_trading_masters
                        SET follower_count = follower_count - 1
                        WHERE id = %s AND follower_count > 0
                    """, (master_id,))
                    
                conn.commit()
                logger.info(f"User {follower_id} stopped following master {master_id}")
    
    async def get_following(self, follower_id: str) -> List[dict]:
        """Get list of masters being followed"""
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        f.id as subscription_id,
                        f.master_id,
                        f.copy_mode,
                        f.risk_multiplier,
                        f.is_active,
                        f.created_at,
                        f.total_profit,
                        f.total_trades_copied,
                        m.display_name,
                        m.total_return_percent,
                        m.win_rate
                    FROM copy_trading_followers f
                    JOIN copy_trading_masters m ON f.master_id = m.id
                    WHERE f.follower_id = %s
                    ORDER BY f.created_at DESC
                """, (follower_id,))
                
                return [dict(row) for row in cur.fetchall()]
    
    # =====================
    # Trade Copying Logic
    # =====================
    
    async def process_master_trade(self, signal: TradeSignal) -> List[dict]:
        """Process a trade signal from master and copy to followers"""
        results = []
        
        # Get all active followers
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        f.*,
                        u.id as user_id
                    FROM copy_trading_followers f
                    JOIN users u ON f.follower_id = u.id
                    WHERE f.master_id = %s AND f.is_active = TRUE
                """, (signal.master_id,))
                
                followers = cur.fetchall()
        
        # Copy trade to each follower
        for follower in followers:
            try:
                settings = CopySettings(
                    follower_id=follower['follower_id'],
                    master_id=signal.master_id,
                    copy_mode=CopyMode(follower['copy_mode']),
                    risk_multiplier=follower['risk_multiplier'],
                    max_lot_size=follower['max_lot_size'],
                    min_lot_size=follower['min_lot_size'],
                    max_drawdown_percent=follower['max_drawdown_percent'],
                    copy_stop_loss=follower['copy_stop_loss'],
                    copy_take_profit=follower['copy_take_profit'],
                    reverse_trades=follower['reverse_trades'],
                    symbols_whitelist=follower['symbols_whitelist'],
                    symbols_blacklist=follower['symbols_blacklist'],
                    is_active=follower['is_active']
                )
                
                # Check symbol filters
                if not self._check_symbol_allowed(signal.symbol, settings):
                    continue
                
                # Calculate follower lot size
                follower_lot = await self._calculate_follower_lot(
                    signal, settings, follower['follower_id']
                )
                
                if follower_lot < settings.min_lot_size:
                    continue
                
                # Create copy trade order
                copy_trade = await self._execute_copy_trade(
                    signal, settings, follower_lot
                )
                
                results.append({
                    "follower_id": follower['follower_id'],
                    "success": True,
                    "trade": copy_trade
                })
                
            except Exception as e:
                logger.error(f"Failed to copy trade for follower {follower['follower_id']}: {e}")
                results.append({
                    "follower_id": follower['follower_id'],
                    "success": False,
                    "error": str(e)
                })
        
        return results
    
    def _check_symbol_allowed(self, symbol: str, settings: CopySettings) -> bool:
        """Check if symbol is allowed for copying"""
        if settings.symbols_blacklist and symbol in settings.symbols_blacklist:
            return False
        if settings.symbols_whitelist and symbol not in settings.symbols_whitelist:
            return False
        return True
    
    async def _calculate_follower_lot(
        self,
        signal: TradeSignal,
        settings: CopySettings,
        follower_id: str
    ) -> float:
        """Calculate lot size for follower based on copy mode"""
        # Get follower account balance
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT balance FROM trading_accounts
                    WHERE user_id = %s AND is_primary = TRUE
                """, (follower_id,))
                
                result = cur.fetchone()
                follower_balance = result['balance'] if result else 0
        
        # Get master account balance
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT ta.balance 
                    FROM trading_accounts ta
                    JOIN copy_trading_masters m ON ta.user_id = m.user_id
                    WHERE m.id = %s AND ta.is_primary = TRUE
                """, (signal.master_id,))
                
                result = cur.fetchone()
                master_balance = result['balance'] if result else 10000
        
        lot_size = 0.0
        
        if settings.copy_mode == CopyMode.PROPORTIONAL:
            # Scale lot size based on balance ratio
            ratio = follower_balance / master_balance if master_balance > 0 else 0
            lot_size = signal.lot_size * ratio * settings.risk_multiplier
            
        elif settings.copy_mode == CopyMode.FIXED_LOT:
            lot_size = settings.risk_multiplier  # risk_multiplier used as fixed lot
            
        elif settings.copy_mode == CopyMode.FIXED_RISK:
            # Calculate lot based on fixed risk percentage
            risk_percent = settings.risk_multiplier
            sl_pips = abs(signal.open_price - signal.stop_loss) / 0.0001 if signal.stop_loss else 50
            pip_value = 10  # Approximate for major pairs
            lot_size = (follower_balance * risk_percent / 100) / (sl_pips * pip_value)
            
        elif settings.copy_mode == CopyMode.MIRROR:
            lot_size = signal.lot_size
        
        # Apply limits
        lot_size = min(lot_size, settings.max_lot_size)
        lot_size = round(lot_size, 2)
        
        return lot_size
    
    async def _execute_copy_trade(
        self,
        signal: TradeSignal,
        settings: CopySettings,
        lot_size: float
    ) -> dict:
        """Execute the copy trade for a follower"""
        direction = signal.direction
        if settings.reverse_trades:
            direction = 'sell' if signal.direction == 'buy' else 'buy'
        
        trade_data = {
            "follower_id": settings.follower_id,
            "master_id": signal.master_id,
            "master_ticket": signal.ticket,
            "symbol": signal.symbol,
            "direction": direction,
            "lot_size": lot_size,
            "open_price": signal.open_price,
            "stop_loss": signal.stop_loss if settings.copy_stop_loss else None,
            "take_profit": signal.take_profit if settings.copy_take_profit else None,
            "status": "pending"
        }
        
        # Store copy trade order
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO copy_trades
                    (follower_id, master_id, master_ticket, symbol, direction,
                     lot_size, open_price, stop_loss, take_profit, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    trade_data['follower_id'], trade_data['master_id'],
                    trade_data['master_ticket'], trade_data['symbol'],
                    trade_data['direction'], trade_data['lot_size'],
                    trade_data['open_price'], trade_data['stop_loss'],
                    trade_data['take_profit'], trade_data['status']
                ))
                
                result = cur.fetchone()
                trade_data['id'] = result['id']
                conn.commit()
        
        # Publish to Redis for execution
        await self.redis.publish(
            f"copy_trade:{settings.follower_id}",
            str(trade_data)
        )
        
        logger.info(f"Copy trade created for follower {settings.follower_id}")
        
        return trade_data
    
    # =====================
    # Analytics
    # =====================
    
    async def get_copy_performance(
        self,
        follower_id: str,
        master_id: Optional[str] = None
    ) -> dict:
        """Get copy trading performance stats"""
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                where_clause = "WHERE ct.follower_id = %s"
                params = [follower_id]
                
                if master_id:
                    where_clause += " AND ct.master_id = %s"
                    params.append(master_id)
                
                cur.execute(f"""
                    SELECT 
                        COUNT(*) as total_trades,
                        SUM(CASE WHEN ct.profit > 0 THEN 1 ELSE 0 END) as winning_trades,
                        SUM(ct.profit) as total_profit,
                        AVG(ct.profit) as avg_profit,
                        MAX(ct.profit) as best_trade,
                        MIN(ct.profit) as worst_trade
                    FROM copy_trades ct
                    {where_clause}
                    AND ct.status = 'closed'
                """, params)
                
                result = cur.fetchone()
                
                if not result or result['total_trades'] == 0:
                    return {
                        "total_trades": 0,
                        "winning_trades": 0,
                        "win_rate": 0,
                        "total_profit": 0,
                        "avg_profit": 0,
                        "best_trade": 0,
                        "worst_trade": 0
                    }
                
                return {
                    "total_trades": result['total_trades'],
                    "winning_trades": result['winning_trades'],
                    "win_rate": (result['winning_trades'] / result['total_trades']) * 100,
                    "total_profit": float(result['total_profit'] or 0),
                    "avg_profit": float(result['avg_profit'] or 0),
                    "best_trade": float(result['best_trade'] or 0),
                    "worst_trade": float(result['worst_trade'] or 0)
                }


# Create singleton instance
copy_trading_service = CopyTradingService()

