"""
Seed Default Robot Definition
Creates the default XAUUSD trading robot
"""
import asyncio
import sys
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import async_session_maker
from app.models.robot_definition import RobotDefinition


async def seed_default_robot():
    """Create default robot definition"""
    
    async with async_session_maker() as session:
        # Check if robot already exists
        from sqlalchemy import select
        result = await session.execute(
            select(RobotDefinition).where(RobotDefinition.name == "XAUUSD Trend Engine")
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            print("✅ Default robot already exists")
            return
        
        # Create default robot
        robot = RobotDefinition(
            name="XAUUSD Trend Engine",
            version="1.0.0",
            description="Advanced XAUUSD (Gold) trend-following robot with intelligent risk management",
            
            # Safe parameters users can modify
            allowed_params={
                "risk_per_trade": {
                    "type": "float",
                    "min": 0.25,
                    "max": 2.0,
                    "default": 1.0,
                    "description": "Percentage of account balance to risk per trade"
                },
                "timeframe": {
                    "type": "enum",
                    "values": ["M5", "M15", "M30", "H1", "H4"],
                    "default": "M15",
                    "description": "Trading timeframe"
                },
                "max_daily_trades": {
                    "type": "int",
                    "min": 1,
                    "max": 10,
                    "default": 5,
                    "description": "Maximum number of trades per day"
                },
                "max_drawdown": {
                    "type": "float",
                    "min": 5.0,
                    "max": 30.0,
                    "default": 10.0,
                    "description": "Maximum allowed drawdown percentage"
                },
                "news_filter": {
                    "type": "boolean",
                    "default": True,
                    "description": "Avoid trading during high-impact news"
                },
                "trailing_stop": {
                    "type": "boolean",
                    "default": True,
                    "description": "Enable trailing stop loss"
                },
                "trailing_stop_distance": {
                    "type": "int",
                    "min": 5,
                    "max": 50,
                    "default": 20,
                    "description": "Trailing stop distance in pips"
                },
                "trading_pairs": {
                    "type": "array",
                    "values": ["XAUUSD", "XAGUSD", "EURUSD", "GBPUSD"],
                    "default": ["XAUUSD"],
                    "description": "Trading symbols"
                }
            },
            
            # Locked parameters users CANNOT modify
            locked_params=[
                "entry_logic",
                "exit_logic",
                "magic_number",
                "strategy_secret",
                "risk_multiplier_internal",
                "position_sizing_algorithm",
                "ema_period_fast",
                "ema_period_slow",
                "rsi_period",
                "rsi_oversold",
                "rsi_overbought"
            ],
            
            # Default safe configuration
            default_config={
                "risk_per_trade": 1.0,
                "timeframe": "M15",
                "max_daily_trades": 5,
                "max_drawdown": 10.0,
                "news_filter": True,
                "trailing_stop": True,
                "trailing_stop_distance": 20,
                "trading_pairs": ["XAUUSD"]
            },
            
            strategy_code_ref="xauusd_trend_v1",
            is_active="true"
        )
        
        session.add(robot)
        await session.commit()
        
        print("✅ Default robot created successfully")
        print(f"   Name: {robot.name}")
        print(f"   Version: {robot.version}")
        print(f"   ID: {robot.id}")


if __name__ == "__main__":
    print("🤖 Seeding default robot definition...")
    asyncio.run(seed_default_robot())
    print("✅ Done!")
