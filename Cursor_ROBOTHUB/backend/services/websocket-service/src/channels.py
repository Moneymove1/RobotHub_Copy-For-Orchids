"""
WebSocket Channel Definitions
Defines available channels and their purposes
"""
from typing import Optional

# Channel prefixes
CHANNEL_PREFIXES = {
    "TRADES": "trades",
    "SIGNALS": "signals",
    "ROBOT_STATUS": "robot_status",
    "MARKET_DATA": "market_data",
    "NOTIFICATIONS": "notifications",
    "ROBOT": "robot",  # robot:{robot_id}
    "USER": "user",  # user:{user_id}
}

def get_trade_channel(user_id: str) -> str:
    """Get channel name for user's trades"""
    return f"{CHANNEL_PREFIXES['TRADES']}:{user_id}"

def get_signal_channel(symbol: Optional[str] = None) -> str:
    """Get channel name for signals"""
    if symbol:
        return f"{CHANNEL_PREFIXES['SIGNALS']}:{symbol}"
    return CHANNEL_PREFIXES['SIGNALS']

def get_robot_status_channel(robot_id: str) -> str:
    """Get channel name for robot status updates"""
    return f"{CHANNEL_PREFIXES['ROBOT_STATUS']}:{robot_id}"

def get_market_data_channel(symbol: str) -> str:
    """Get channel name for market data"""
    return f"{CHANNEL_PREFIXES['MARKET_DATA']}:{symbol}"

def get_notification_channel(user_id: str) -> str:
    """Get channel name for user notifications"""
    return f"{CHANNEL_PREFIXES['NOTIFICATIONS']}:{user_id}"

def get_user_channel(user_id: str) -> str:
    """Get channel name for user-specific updates"""
    return f"{CHANNEL_PREFIXES['USER']}:{user_id}"

# List of all channel types
ALL_CHANNELS = list(CHANNEL_PREFIXES.values())

