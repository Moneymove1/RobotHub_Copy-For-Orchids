"""
Robot Service
Robot control and monitoring
"""
import logging
from typing import Dict, Any, Optional
import logging
import asyncio
import random
from typing import Dict, Any, Optional
from datetime import datetime
from app.core.redis import cache
from app.core.websocket import manager
from app.core.database import async_session_maker
from app.models.vm_resource import VmResource
from app.models.user_session import UserSession
from app.services.pytrader_bridge import PyTraderBridge
from app.services.strategy_engine.engine import get_engine, create_engine, MarketSnapshot
from app.services.strategy_engine.state import create_state_manager

logger = logging.getLogger(__name__)


class RobotService:
    """Trading robot control service"""
    
    def __init__(self):
        self.cache_prefix = "robot"
        self.active_simulations: Dict[str, asyncio.Task] = {}
    
    async def start(self, user_id: str) -> bool:
        """Start robot for user"""
        try:
            # Store robot state in Redis
            await cache.set(
                f"{self.cache_prefix}:{user_id}:status",
                {
                    "status": "running",
                    "startedAt": datetime.utcnow().isoformat(),
                    "todayTrades": 0,
                    "todayProfit": 0.0,
                    "openPositions": 0,
                },
                ttl=86400 * 7  # 7 days
            )
            
            logger.info(f"Robot started for user {user_id}")
            
            # Start execution loop in background
            if user_id not in self.active_simulations or self.active_simulations[user_id].done():
                self.active_simulations[user_id] = asyncio.create_task(
                    self._execution_loop(user_id)
                )

            # Broadcast status update
            await manager.send_personal_message(user_id, {
                "type": "robot_status",
                "payload": {"status": "running", "timestamp": datetime.utcnow().isoformat()}
            })
            return True
        except Exception as e:
            logger.error(f"Failed to start robot: {e}")
            raise
    
    async def stop(self, user_id: str) -> bool:
        """Stop robot for user"""
        try:
            # Update robot state
            status = await cache.get(f"{self.cache_prefix}:{user_id}:status")
            if status:
                status["status"] = "stopped"
                status["stoppedAt"] = datetime.utcnow().isoformat()
                await cache.set(
                    f"{self.cache_prefix}:{user_id}:status",
                    status,
                    ttl=86400 * 7
                )
            
            # Stop simulation loop
            if user_id in self.active_simulations:
                self.active_simulations[user_id].cancel()
                del self.active_simulations[user_id]

            logger.info(f"Robot stopped for user {user_id}")
            # Broadcast status update
            await manager.send_personal_message(user_id, {
                "type": "robot_status",
                "payload": {"status": "stopped", "timestamp": datetime.utcnow().isoformat()}
            })
            return True
        except Exception as e:
            logger.error(f"Failed to stop robot: {e}")
            raise
    
    async def get_status(self, user_id: str) -> Dict[str, Any]:
        """Get robot status"""
        status = await cache.get(f"{self.cache_prefix}:{user_id}:status")
        
        if not status:
            return {
                "status": "stopped",
                "uptime": 0,
                "todayTrades": 0,
                "todayProfit": 0.0,
                "openPositions": 0,
                "lastActivity": None,
            }
        
        # Calculate uptime
        uptime = 0
        if status.get("status") == "running" and status.get("startedAt"):
            started = datetime.fromisoformat(status["startedAt"])
            uptime = int((datetime.utcnow() - started).total_seconds())
        
        return {
            "status": status.get("status", "stopped"),
            "uptime": uptime,
            "todayTrades": status.get("todayTrades", 0),
            "todayProfit": status.get("todayProfit", 0.0),
            "openPositions": status.get("openPositions", 0),
            "lastActivity": status.get("lastActivity"),
        }
    
    async def sync_config(self, user_id: str, config: Dict[str, Any]) -> bool:
        """Sync configuration to robot"""
        try:
            # Store config in Redis for robot to pick up
            await cache.set(
                f"{self.cache_prefix}:{user_id}:config",
                config,
                ttl=86400 * 30  # 30 days
            )
            
            # Notify robot of config change
            await cache.set(
                f"{self.cache_prefix}:{user_id}:config_updated",
                {"timestamp": datetime.utcnow().isoformat()},
                ttl=300  # 5 minutes
            )
            
            logger.info(f"Config synced for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to sync config: {e}")
            raise
    
    async def update_stats(
        self,
        user_id: str,
        trades: int = 0,
        profit: float = 0.0,
        positions: int = 0
    ) -> bool:
        """Update robot statistics (called by robot)"""
        try:
            status = await cache.get(f"{self.cache_prefix}:{user_id}:status") or {}
            
            status["todayTrades"] = status.get("todayTrades", 0) + trades
            status["todayProfit"] = status.get("todayProfit", 0.0) + profit
            status["openPositions"] = positions
            status["lastActivity"] = datetime.utcnow().isoformat()
            
            
            await cache.set(
                f"{self.cache_prefix}:{user_id}:status",
                status,
                ttl=86400 * 7
            )
            
            # Broadcast metrics update
            await manager.send_personal_message(user_id, {
                "type": "robot_metrics",
                "payload": {
                    "todayTrades": status["todayTrades"],
                    "todayProfit": status["todayProfit"],
                    "openPositions": status["openPositions"],
                    "timestamp": datetime.utcnow().isoformat()
                }
            })
            
            return True
        except Exception as e:
            logger.error(f"Failed to update stats: {e}")
            return False
    
    async def _execution_loop(self, user_id: str):
        """
        Real execution loop
        Connects to user's VM and executes strategy
        """
        logger.info(f"Starting execution loop for user {user_id}")
        
        # 1. Get User's VM Connection Details
        async with async_session_maker() as db:
            # We assume the user has an 'active' VM assigned
            # In a real scenario, we might look up by specific robot instance ID
            # For this MVP, we look up "allocated" VM for the user
            # We also need the account_id which we might store in robot config
            
            # Simple lookup: get any allocated VM for user
            from sqlalchemy import select
            import uuid as uuid_module
            
            user_uuid = uuid_module.UUID(user_id) if isinstance(user_id, str) else user_id
            
            result = await db.execute(
                select(VmResource).where(
                    VmResource.user_id == user_uuid,
                    VmResource.status == 'allocated'
                )
            )
            vm = result.scalar_one_or_none()

            
            if not vm:
                logger.error(f"No VM found for user {user_id} - stopping robot")
                await self.stop(user_id)
                return

            bridge = PyTraderBridge(host=vm.host, port=vm.port or 5555)
            
            # 2. Connect to Bridge
            if not await bridge.connect():
                logger.error(f"Failed to connect to bridge at {vm.host}:{vm.port}")
                # Retry logic or stop? For now, we wait and retry
                await asyncio.sleep(5)
                if not await bridge.connect():
                     await self.stop(user_id)
                     return

        # 3. Get Strategy Engine
        # Ensure engine is created
        engine = get_engine(user_id)
        if not engine:
            engine = create_engine(user_id)
            
        try:
            while True:
                # Loop Frequency (e.g., 1s for HFT, 5s normal)
                await asyncio.sleep(1)
                
                # Check status
                status = await self.get_status(user_id)
                if status["status"] != "running":
                    break

                # 4. Fetch Market Data
                # Assume we are trading EURUSD for now, or get from config
                symbol = "EURUSD" 
                
                quote = await bridge.get_quote(symbol)
                account_info = await bridge.get_account_info()
                open_positions = await bridge.get_open_positions()
                candles = await bridge.get_candles(symbol, "H1", 20)
                
                if not quote or not account_info:
                    logger.warning("Missing data from bridge")
                    continue
                
                # 5. Build Snapshot
                snapshot = MarketSnapshot(
                    symbol=symbol,
                    timeframe="H1",
                    open=[c['open'] for c in candles],
                    high=[c['high'] for c in candles],
                    low=[c['low'] for c in candles],
                    close=[c['close'] for c in candles],
                    volume=[c['tick_volume'] for c in candles],
                    bid=quote['bid'],
                    ask=quote['ask'],
                    spread=quote['spread'],
                    balance=account_info.balance,
                    equity=account_info.equity,
                    margin_free=account_info.free_margin,
                    open_trades=len(open_positions),
                    # approximate daily pnl/trades from partial history or Redis
                    daily_trades=0, 
                    daily_pnl=0.0
                )
                
                # 6. Evaluate Strategy
                decision = engine.evaluate(snapshot)
                
                # 7. Execute Decision
                if decision.should_trade:
                    if decision.direction == "buy":
                        await bridge.open_trade(
                            symbol=decision.symbol, 
                            order_type="buy", 
                            volume=decision.lot_size,
                            stop_loss=decision.stop_loss,
                            take_profit=decision.take_profit,
                            comment=f"Robot {user_id}"
                        )
                    elif decision.direction == "sell":
                        await bridge.open_trade(
                            symbol=decision.symbol, 
                            order_type="sell", 
                            volume=decision.lot_size,
                            stop_loss=decision.stop_loss,
                            take_profit=decision.take_profit,
                            comment=f"Robot {user_id}"
                        )
                        
                    # Notify User
                    await manager.send_personal_message(user_id, {
                        "type": "trade_signal",
                        "payload": decision.to_dict()
                    })

                # 8. Update Stats
                await self.update_stats(
                    user_id, 
                    trades=len(open_positions), # rough prox
                    profit=account_info.equity - account_info.balance, # floating PL
                    positions=len(open_positions)
                )

        except asyncio.CancelledError:
            logger.info(f"Execution loop cancelled for user {user_id}")
        except Exception as e:
            logger.error(f"Error in execution loop for user {user_id}: {e}", exc_info=True)
        finally:
            await bridge.disconnect()
            logger.info(f"Execution loop ended for user {user_id}")


robot_service = RobotService()

