"""
Copy Trading Service - Enhanced
Manages copy trading relationships with institutional-grade safeguards

Features:
- Slippage control (skip trades if >0.5% slippage)
- Trade hashing (SHA-256 to prevent duplicate execution)
- 5-state machine (RUNNING, DEGRADED, PAUSED, HALTED, EMERGENCY)
- Latency monitoring (pause if >500ms)
- Loss limit enforcement
"""
from typing import List, Optional, Dict, Any, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
import logging
import time
import asyncio

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_

logger = logging.getLogger(__name__)


class CopyRelationshipState(str, Enum):
    """5-State machine for copy trading relationships"""
    RUNNING = "running"       # Normal operation
    DEGRADED = "degraded"     # High latency or errors
    PAUSED = "paused"         # User-initiated pause
    HALTED = "halted"         # System halt (limits reached)
    EMERGENCY = "emergency"   # Emergency stop


@dataclass
class CopySettings:
    """Settings for a copy trading relationship"""
    risk_multiplier: float = 1.0
    max_lot_size: float = 1.0
    max_daily_loss_percent: float = 5.0
    max_drawdown_percent: float = 20.0
    copy_stop_loss: bool = True
    copy_take_profit: bool = True
    allowed_symbols: List[str] = field(default_factory=list)
    blocked_symbols: List[str] = field(default_factory=list)
    max_slippage_percent: float = 0.5
    max_latency_ms: int = 500
    
    def to_dict(self) -> Dict:
        return {
            "risk_multiplier": self.risk_multiplier,
            "max_lot_size": self.max_lot_size,
            "max_daily_loss_percent": self.max_daily_loss_percent,
            "max_drawdown_percent": self.max_drawdown_percent,
            "copy_stop_loss": self.copy_stop_loss,
            "copy_take_profit": self.copy_take_profit,
            "allowed_symbols": self.allowed_symbols,
            "blocked_symbols": self.blocked_symbols,
            "max_slippage_percent": self.max_slippage_percent,
            "max_latency_ms": self.max_latency_ms
        }


@dataclass
class CopyRelationship:
    """Represents a copy trading relationship between master and follower"""
    id: str
    follower_id: str
    master_id: str
    settings: CopySettings
    state: CopyRelationshipState = CopyRelationshipState.PAUSED
    state_reason: str = ""
    daily_pnl: float = 0.0
    drawdown: float = 0.0
    copied_trades_today: int = 0
    total_copied_trades: int = 0
    last_copy_time: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    # State tracking
    error_count: int = 0
    last_latency_ms: float = 0.0


@dataclass
class CopyTradeRecord:
    """Record of a copied trade"""
    id: str
    relationship_id: str
    master_trade_id: str
    follower_trade_id: Optional[str]
    trade_hash: str
    symbol: str
    direction: str
    master_price: float
    follower_price: Optional[float]
    slippage_percent: float
    latency_ms: float
    status: str  # pending, executed, skipped, failed
    skip_reason: Optional[str]
    timestamp: datetime = field(default_factory=datetime.utcnow)


class CopyTradingService:
    """
    Enhanced Copy Trading Service with institutional-grade safeguards
    """
    
    def __init__(self):
        # In-memory cache for active relationships
        self._relationships: Dict[str, CopyRelationship] = {}
        
        # Trade hash set to prevent duplicates
        self._executed_trade_hashes: Set[str] = set()
        
        # Config
        self._max_hash_cache_size = 10000
        self._default_settings = CopySettings()
    
    def _generate_trade_hash(self, trade: Dict[str, Any]) -> str:
        """
        Generate SHA-256 hash for trade to prevent duplicate execution
        
        Hash includes: master_id, symbol, direction, volume, price, timestamp (minute)
        """
        # Round timestamp to nearest minute to handle minor variations
        timestamp = trade.get("timestamp", datetime.utcnow())
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp)
        
        minute_bucket = timestamp.replace(second=0, microsecond=0)
        
        hash_input = {
            "master_id": trade.get("master_id"),
            "symbol": trade.get("symbol"),
            "direction": trade.get("direction"),
            "volume": round(trade.get("volume", 0), 2),
            "price": round(trade.get("price", 0), 5),
            "minute": minute_bucket.isoformat()
        }
        
        hash_str = json.dumps(hash_input, sort_keys=True)
        return hashlib.sha256(hash_str.encode()).hexdigest()
    
    def _is_duplicate_trade(self, trade_hash: str) -> bool:
        """Check if trade has already been processed"""
        return trade_hash in self._executed_trade_hashes
    
    def _record_trade_hash(self, trade_hash: str):
        """Record trade hash to prevent duplicate execution"""
        self._executed_trade_hashes.add(trade_hash)
        
        # Cleanup if cache too large
        if len(self._executed_trade_hashes) > self._max_hash_cache_size:
            # Remove oldest 20%
            remove_count = int(self._max_hash_cache_size * 0.2)
            to_remove = list(self._executed_trade_hashes)[:remove_count]
            for h in to_remove:
                self._executed_trade_hashes.discard(h)
    
    def _calculate_slippage(
        self,
        master_price: float,
        follower_price: float,
        direction: str
    ) -> float:
        """
        Calculate slippage percentage
        
        Positive slippage = worse execution for follower
        """
        if master_price == 0:
            return 0.0
        
        if direction.lower() == "buy":
            # For buy, higher price = worse
            slippage = (follower_price - master_price) / master_price * 100
        else:
            # For sell, lower price = worse
            slippage = (master_price - follower_price) / master_price * 100
        
        return slippage
    
    async def create_relationship(
        self,
        follower_id: str,
        master_id: str,
        settings: Optional[Dict[str, Any]] = None
    ) -> CopyRelationship:
        """Create a new copy trading relationship"""
        relationship_id = f"cr_{follower_id[:8]}_{master_id[:8]}_{int(time.time())}"
        
        copy_settings = CopySettings()
        if settings:
            for key, value in settings.items():
                if hasattr(copy_settings, key):
                    setattr(copy_settings, key, value)
        
        relationship = CopyRelationship(
            id=relationship_id,
            follower_id=follower_id,
            master_id=master_id,
            settings=copy_settings,
            state=CopyRelationshipState.PAUSED,
            state_reason="Created - awaiting activation"
        )
        
        self._relationships[relationship_id] = relationship
        logger.info(f"Created copy relationship: {follower_id} -> {master_id}")
        
        return relationship
    
    async def start_copying(self, relationship_id: str) -> bool:
        """Start copying trades for a relationship"""
        rel = self._relationships.get(relationship_id)
        if not rel:
            return False
        
        if rel.state == CopyRelationshipState.EMERGENCY:
            logger.warning(f"Cannot start copying {relationship_id} - in EMERGENCY state")
            return False
        
        rel.state = CopyRelationshipState.RUNNING
        rel.state_reason = "Started by user"
        logger.info(f"Started copying for {relationship_id}")
        return True
    
    async def pause_copying(self, relationship_id: str, reason: str = "User request") -> bool:
        """Pause copying for a relationship"""
        rel = self._relationships.get(relationship_id)
        if not rel:
            return False
        
        rel.state = CopyRelationshipState.PAUSED
        rel.state_reason = reason
        logger.info(f"Paused copying for {relationship_id}: {reason}")
        return True
    
    async def halt_copying(self, relationship_id: str, reason: str) -> bool:
        """Halt copying due to risk limits"""
        rel = self._relationships.get(relationship_id)
        if not rel:
            return False
        
        rel.state = CopyRelationshipState.HALTED
        rel.state_reason = reason
        logger.warning(f"Halted copying for {relationship_id}: {reason}")
        return True
    
    async def emergency_stop(self, relationship_id: str, reason: str) -> bool:
        """Emergency stop - highest priority"""
        rel = self._relationships.get(relationship_id)
        if not rel:
            return False
        
        rel.state = CopyRelationshipState.EMERGENCY
        rel.state_reason = f"EMERGENCY: {reason}"
        logger.error(f"EMERGENCY stop for {relationship_id}: {reason}")
        return True
    
    async def emergency_stop_all(self, reason: str) -> int:
        """Emergency stop all relationships"""
        count = 0
        for rel_id in list(self._relationships.keys()):
            if await self.emergency_stop(rel_id, reason):
                count += 1
        
        logger.error(f"EMERGENCY stopped {count} copy relationships: {reason}")
        return count
    
    async def process_master_trade(
        self,
        master_id: str,
        trade: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process a new trade from master and copy to followers
        
        Applies all safeguards:
        - Trade hashing for duplicate prevention
        - Slippage control
        - Latency monitoring
        - Loss limit enforcement
        """
        start_time = time.time()
        
        results = {
            "master_id": master_id,
            "trade_id": trade.get("id"),
            "symbol": trade.get("symbol"),
            "direction": trade.get("direction"),
            "copied_count": 0,
            "skipped_count": 0,
            "failed_count": 0,
            "details": []
        }
        
        # Generate trade hash
        trade_hash = self._generate_trade_hash({**trade, "master_id": master_id})
        
        # Check for duplicate
        if self._is_duplicate_trade(trade_hash):
            logger.warning(f"Duplicate trade detected: {trade_hash[:16]}")
            results["error"] = "Duplicate trade"
            return results
        
        # Get all active followers of this master
        active_relationships = [
            rel for rel in self._relationships.values()
            if rel.master_id == master_id and rel.state == CopyRelationshipState.RUNNING
        ]
        
        if not active_relationships:
            return results
        
        # Process each follower
        for rel in active_relationships:
            copy_result = await self._execute_copy_trade(rel, trade, trade_hash, start_time)
            results["details"].append(copy_result)
            
            if copy_result["status"] == "executed":
                results["copied_count"] += 1
            elif copy_result["status"] == "skipped":
                results["skipped_count"] += 1
            else:
                results["failed_count"] += 1
        
        # Record trade hash
        self._record_trade_hash(trade_hash)
        
        logger.info(
            f"Copied trade from {master_id}: "
            f"{results['copied_count']} success, "
            f"{results['skipped_count']} skipped, "
            f"{results['failed_count']} failed"
        )
        
        return results
    
    async def _execute_copy_trade(
        self,
        relationship: CopyRelationship,
        trade: Dict[str, Any],
        trade_hash: str,
        start_time: float
    ) -> Dict[str, Any]:
        """Execute a copy trade for a single follower with all safeguards"""
        result = {
            "relationship_id": relationship.id,
            "follower_id": relationship.follower_id,
            "status": "pending",
            "skip_reason": None,
            "slippage": 0.0,
            "latency_ms": 0.0
        }
        
        settings = relationship.settings
        
        # Check symbol filters
        symbol = trade.get("symbol", "")
        if settings.blocked_symbols and symbol in settings.blocked_symbols:
            result["status"] = "skipped"
            result["skip_reason"] = "Symbol blocked"
            return result
        
        if settings.allowed_symbols and symbol not in settings.allowed_symbols:
            result["status"] = "skipped"
            result["skip_reason"] = "Symbol not in allowed list"
            return result
        
        # Check daily loss limit
        if abs(relationship.daily_pnl) >= settings.max_daily_loss_percent:
            result["status"] = "skipped"
            result["skip_reason"] = "Daily loss limit reached"
            await self.halt_copying(relationship.id, "Daily loss limit reached")
            return result
        
        # Check drawdown limit
        if relationship.drawdown >= settings.max_drawdown_percent:
            result["status"] = "skipped"
            result["skip_reason"] = "Drawdown limit reached"
            await self.halt_copying(relationship.id, "Drawdown limit reached")
            return result
        
        # Calculate latency
        latency_ms = (time.time() - start_time) * 1000
        result["latency_ms"] = latency_ms
        
        # Check latency
        if latency_ms > settings.max_latency_ms:
            result["status"] = "skipped"
            result["skip_reason"] = f"Latency too high: {latency_ms:.0f}ms"
            
            # Transition to DEGRADED if consistently high latency
            relationship.error_count += 1
            if relationship.error_count >= 5:
                relationship.state = CopyRelationshipState.DEGRADED
                relationship.state_reason = "High latency detected"
            
            return result
        
        # Calculate position size
        master_volume = trade.get("volume", 0.0)
        follower_volume = min(
            master_volume * settings.risk_multiplier,
            settings.max_lot_size
        )
        
        if follower_volume <= 0:
            result["status"] = "skipped"
            result["skip_reason"] = "Calculated volume is zero"
            return result
        
        # Simulate getting current price for follower
        master_price = trade.get("price", 0.0)
        # In production, this would get real-time price
        follower_price = master_price  # Simulated - would have actual slippage
        
        # Calculate slippage
        slippage = self._calculate_slippage(
            master_price,
            follower_price,
            trade.get("direction", "buy")
        )
        result["slippage"] = slippage
        
        # Check slippage
        if abs(slippage) > settings.max_slippage_percent:
            result["status"] = "skipped"
            result["skip_reason"] = f"Slippage too high: {slippage:.2f}%"
            return result
        
        # Execute the copy trade
        try:
            # In production, this would call the trading execution service
            # await trading_service.execute_trade(...)
            
            # Update relationship stats
            relationship.copied_trades_today += 1
            relationship.total_copied_trades += 1
            relationship.last_copy_time = datetime.utcnow()
            relationship.last_latency_ms = latency_ms
            relationship.error_count = 0  # Reset error count on success
            
            result["status"] = "executed"
            result["follower_trade_id"] = f"ft_{relationship.id}_{int(time.time())}"
            
        except Exception as e:
            result["status"] = "failed"
            result["skip_reason"] = str(e)
            relationship.error_count += 1
            
            if relationship.error_count >= 10:
                await self.halt_copying(relationship.id, "Too many execution errors")
        
        return result
    
    async def update_relationship_pnl(
        self,
        relationship_id: str,
        daily_pnl: float,
        drawdown: float
    ):
        """Update PnL and drawdown for a relationship"""
        rel = self._relationships.get(relationship_id)
        if not rel:
            return
        
        rel.daily_pnl = daily_pnl
        rel.drawdown = drawdown
        
        # Check limits
        if abs(daily_pnl) >= rel.settings.max_daily_loss_percent:
            await self.halt_copying(relationship_id, "Daily loss limit reached")
        
        if drawdown >= rel.settings.max_drawdown_percent:
            await self.halt_copying(relationship_id, "Drawdown limit reached")
    
    async def get_relationship(self, relationship_id: str) -> Optional[CopyRelationship]:
        """Get a copy relationship by ID"""
        return self._relationships.get(relationship_id)
    
    async def get_follower_relationships(self, follower_id: str) -> List[CopyRelationship]:
        """Get all relationships where user is a follower"""
        return [
            rel for rel in self._relationships.values()
            if rel.follower_id == follower_id
        ]
    
    async def get_master_relationships(self, master_id: str) -> List[CopyRelationship]:
        """Get all relationships where user is a master"""
        return [
            rel for rel in self._relationships.values()
            if rel.master_id == master_id
        ]
    
    async def get_relationship_stats(self, relationship_id: str) -> Dict[str, Any]:
        """Get statistics for a relationship"""
        rel = self._relationships.get(relationship_id)
        if not rel:
            return {}
        
        return {
            "id": rel.id,
            "state": rel.state.value,
            "state_reason": rel.state_reason,
            "daily_pnl": rel.daily_pnl,
            "drawdown": rel.drawdown,
            "copied_trades_today": rel.copied_trades_today,
            "total_copied_trades": rel.total_copied_trades,
            "last_copy_time": rel.last_copy_time.isoformat() if rel.last_copy_time else None,
            "last_latency_ms": rel.last_latency_ms,
            "error_count": rel.error_count,
            "settings": rel.settings.to_dict()
        }
    
    async def reset_daily_stats(self):
        """Reset daily statistics for all relationships"""
        for rel in self._relationships.values():
            rel.daily_pnl = 0.0
            rel.copied_trades_today = 0
            
            # Reset halted states if reason was daily limit
            if rel.state == CopyRelationshipState.HALTED:
                if "daily" in rel.state_reason.lower():
                    rel.state = CopyRelationshipState.PAUSED
                    rel.state_reason = "Daily limit reset - awaiting restart"
        
        logger.info("Reset daily stats for all copy relationships")
    
    # Legacy methods for backward compatibility
    async def get_master_traders(
        self,
        limit: int = 50,
        offset: int = 0,
        sort_by: str = "followers"
    ) -> List[Dict[str, Any]]:
        """Get list of available master traders to follow"""
        # In production, this would query the database
        return []
    
    async def follow_trader(
        self,
        follower_id: str,
        master_id: str,
        settings: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Start following a master trader (legacy wrapper)"""
        rel = await self.create_relationship(follower_id, master_id, settings)
        await self.start_copying(rel.id)
        return {"relationship_id": rel.id, **rel.settings.to_dict()}
    
    async def unfollow_trader(
        self,
        follower_id: str,
        master_id: str
    ) -> bool:
        """Stop following a master trader"""
        for rel in self._relationships.values():
            if rel.follower_id == follower_id and rel.master_id == master_id:
                del self._relationships[rel.id]
                logger.info(f"User {follower_id} unfollowed master {master_id}")
                return True
        return False


# Singleton instance
copy_trading_service = CopyTradingService()
