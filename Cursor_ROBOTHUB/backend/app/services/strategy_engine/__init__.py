"""
Strategy Engine Package
Server-side trading strategy logic with IP protection

This module contains:
- Indicators: RSI, MACD, EMA, Bollinger Bands, ADX calculations
- Scoring: Weighted signal scoring with encrypted weights
- Filters: News, spread, session, volatility filters
- Risk: Position sizing and risk management
- State: Robot state machine management
- Engine: Core orchestration
"""

from .engine import StrategyEngine, create_engine, get_engine, remove_engine, list_engines
from .indicators import IndicatorCalculator
from .scoring import SignalScorer, SignalScore
from .filters import MarketFilters
from .risk import RiskManager
from .state import RobotState, RobotStateManager

__all__ = [
    "StrategyEngine",
    "create_engine",
    "get_engine",
    "remove_engine",
    "list_engines",
    "IndicatorCalculator", 
    "SignalScorer",
    "SignalScore",
    "MarketFilters",
    "RiskManager",
    "RobotState",
    "RobotStateManager",
]
