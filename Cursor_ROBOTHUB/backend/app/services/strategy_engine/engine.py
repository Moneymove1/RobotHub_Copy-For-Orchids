"""
Strategy Engine - Core Orchestration
Main entry point for strategy evaluation
"""
import logging
from typing import Dict, Optional, List, Any
from datetime import datetime
from dataclasses import dataclass
import json

from .indicators import IndicatorCalculator, IndicatorValues
from .scoring import SignalScorer, SignalScore, SignalDirection
from .filters import MarketFilters, FilterResult, FilterConfig
from .risk import RiskManager, RiskAssessment, RiskConfig, RiskAction
from .state import RobotStateManager, RobotState, RobotMetrics, create_state_manager

logger = logging.getLogger(__name__)


@dataclass
class TradeDecision:
    """Final trade decision from strategy engine"""
    should_trade: bool
    direction: str  # 'buy', 'sell', 'hold'
    symbol: str
    lot_size: float
    entry_price: float
    stop_loss: float
    take_profit: float
    confidence: float
    strategy_version: str
    
    # Details
    signal: Optional[SignalScore] = None
    risk: Optional[RiskAssessment] = None
    filters: Optional[FilterResult] = None
    
    # Metadata
    reasons: List[str] = None
    warnings: List[str] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.reasons is None:
            self.reasons = []
        if self.warnings is None:
            self.warnings = []
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()
    
    def to_dict(self) -> Dict:
        return {
            "should_trade": self.should_trade,
            "direction": self.direction,
            "symbol": self.symbol,
            "lot_size": self.lot_size,
            "entry_price": self.entry_price,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "confidence": self.confidence,
            "strategy_version": self.strategy_version,
            "reasons": self.reasons,
            "warnings": self.warnings,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class MarketSnapshot:
    """Market data snapshot from EA"""
    symbol: str
    timeframe: str
    
    # OHLCV data (last N candles)
    open: List[float]
    high: List[float]
    low: List[float]
    close: List[float]
    volume: List[float] = None
    
    # Current tick
    bid: float = 0.0
    ask: float = 0.0
    spread: float = 0.0
    
    # Account state
    balance: float = 0.0
    equity: float = 0.0
    margin_free: float = 0.0
    
    # Trading state
    open_trades: int = 0
    daily_trades: int = 0
    daily_pnl: float = 0.0
    max_equity: float = 0.0
    
    # Broker info
    tick_value: float = 10.0
    point: float = 0.0001
    digits: int = 5
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'MarketSnapshot':
        """Create from dictionary"""
        return cls(
            symbol=data.get("symbol", "UNKNOWN"),
            timeframe=data.get("timeframe", "H1"),
            open=data.get("open", []),
            high=data.get("high", []),
            low=data.get("low", []),
            close=data.get("close", []),
            volume=data.get("volume", []),
            bid=data.get("bid", 0.0),
            ask=data.get("ask", 0.0),
            spread=data.get("spread", 0.0),
            balance=data.get("balance", 0.0),
            equity=data.get("equity", 0.0),
            margin_free=data.get("margin_free", 0.0),
            open_trades=data.get("open_trades", 0),
            daily_trades=data.get("daily_trades", 0),
            daily_pnl=data.get("daily_pnl", 0.0),
            max_equity=data.get("max_equity", 0.0),
            tick_value=data.get("tick_value", 10.0),
            point=data.get("point", 0.0001),
            digits=data.get("digits", 5)
        )


class StrategyEngine:
    """
    Main Strategy Engine
    Orchestrates all components for trade decisions
    """
    
    def __init__(
        self,
        robot_id: str,
        encryption_key: Optional[str] = None,
        filter_config: Optional[FilterConfig] = None,
        risk_config: Optional[RiskConfig] = None
    ):
        self.robot_id = robot_id
        
        # Initialize components
        self.indicator_calculator = IndicatorCalculator()
        self.signal_scorer = SignalScorer(encryption_key)
        self.market_filters = MarketFilters(filter_config)
        self.risk_manager = RiskManager(risk_config)
        self.state_manager = create_state_manager(robot_id)
        
        # Configuration
        self._encrypted_weights: Optional[bytes] = None
        self._strategy_version = "v1.0"
        self._min_confidence = 60.0
        
        logger.info(f"Strategy Engine initialized for robot {robot_id}")
    
    def set_strategy_weights(self, encrypted_weights: bytes, version: str):
        """Set encrypted strategy weights"""
        self._encrypted_weights = encrypted_weights
        self._strategy_version = version
        logger.info(f"Strategy weights updated to {version}")
    
    def evaluate(self, snapshot: MarketSnapshot) -> TradeDecision:
        """
        Evaluate market data and make trade decision
        
        This is the main entry point called by the EA or execution service
        
        Args:
            snapshot: Current market snapshot from EA
            
        Returns:
            TradeDecision with all details
        """
        reasons = []
        warnings = []
        
        # Update state manager with current metrics
        metrics = RobotMetrics(
            equity=snapshot.equity,
            balance=snapshot.balance,
            drawdown_percent=self._calculate_drawdown(snapshot),
            daily_pnl_percent=snapshot.daily_pnl,
            open_trades=snapshot.open_trades
        )
        
        state_transition = self.state_manager.update_metrics(metrics)
        if state_transition:
            reasons.append(f"State changed: {state_transition.reason}")
        
        # Check if trading is allowed
        if not self.state_manager.is_trading_allowed:
            return self._create_hold_decision(
                snapshot,
                [f"Robot state: {self.state_manager.state.value}"],
                warnings
            )
        
        # Calculate indicators
        ohlcv = {
            "open": snapshot.open,
            "high": snapshot.high,
            "low": snapshot.low,
            "close": snapshot.close,
            "volume": snapshot.volume or []
        }
        indicators = self.indicator_calculator.calculate_all(ohlcv)
        indicators.current_price = snapshot.bid
        indicators.spread = snapshot.spread
        
        # Apply market filters
        atr_pips = indicators.atr / snapshot.point if snapshot.point > 0 else 0
        filter_result = self.market_filters.check_all(
            spread=snapshot.spread,
            atr=atr_pips,
            symbol=snapshot.symbol
        )
        
        if not filter_result.can_trade:
            reasons.extend(filter_result.reasons)
            return self._create_hold_decision(snapshot, reasons, warnings)
        
        # Score signal
        signal = self.signal_scorer.score_signal(
            indicators,
            self._encrypted_weights
        )
        
        if signal.direction == SignalDirection.HOLD:
            reasons.append("No clear signal")
            reasons.extend(signal.reasons)
            return self._create_hold_decision(snapshot, reasons, warnings)
        
        if signal.confidence < self._min_confidence:
            reasons.append(f"Confidence too low: {signal.confidence}%")
            return self._create_hold_decision(snapshot, reasons, warnings)
        
        # Calculate stop loss in pips
        sl_pips = indicators.atr * 1.5 / snapshot.point if snapshot.point > 0 else 50
        
        # Risk assessment
        drawdown = self._calculate_drawdown(snapshot)
        risk = self.risk_manager.assess_trade(
            balance=snapshot.balance,
            equity=snapshot.equity,
            current_drawdown=drawdown,
            open_trades=snapshot.open_trades,
            daily_loss=snapshot.daily_pnl,
            daily_trades=snapshot.daily_trades,
            symbol=snapshot.symbol,
            stop_loss_pips=sl_pips,
            tick_value=snapshot.tick_value,
            point=snapshot.point
        )
        
        warnings.extend(risk.warnings)
        
        if risk.action == RiskAction.BLOCK:
            reasons.extend(risk.reasons)
            return self._create_hold_decision(snapshot, reasons, warnings)
        
        if risk.action == RiskAction.EMERGENCY_CLOSE:
            self.state_manager.emergency_stop("Risk limits exceeded")
            reasons.append("EMERGENCY: Risk limits exceeded")
            return self._create_emergency_decision(snapshot, reasons, warnings)
        
        # Calculate entry, SL, TP
        entry_price = snapshot.ask if signal.direction == SignalDirection.BUY else snapshot.bid
        
        if signal.direction == SignalDirection.BUY:
            stop_loss = entry_price - (risk.stop_loss_pips * snapshot.point * 10)
            take_profit = entry_price + (risk.take_profit_pips * snapshot.point * 10)
        else:
            stop_loss = entry_price + (risk.stop_loss_pips * snapshot.point * 10)
            take_profit = entry_price - (risk.take_profit_pips * snapshot.point * 10)
        
        # Round to digits
        entry_price = round(entry_price, snapshot.digits)
        stop_loss = round(stop_loss, snapshot.digits)
        take_profit = round(take_profit, snapshot.digits)
        
        reasons.extend(signal.reasons)
        
        return TradeDecision(
            should_trade=True,
            direction=signal.direction.value,
            symbol=snapshot.symbol,
            lot_size=risk.allowed_lot_size,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            confidence=signal.confidence,
            strategy_version=self._strategy_version,
            signal=signal,
            risk=risk,
            filters=filter_result,
            reasons=reasons,
            warnings=warnings
        )
    
    def _calculate_drawdown(self, snapshot: MarketSnapshot) -> float:
        """Calculate current drawdown percentage"""
        if snapshot.max_equity <= 0:
            return 0.0
        return ((snapshot.max_equity - snapshot.equity) / snapshot.max_equity) * 100
    
    def _create_hold_decision(
        self,
        snapshot: MarketSnapshot,
        reasons: List[str],
        warnings: List[str]
    ) -> TradeDecision:
        """Create a HOLD decision"""
        return TradeDecision(
            should_trade=False,
            direction="hold",
            symbol=snapshot.symbol,
            lot_size=0.0,
            entry_price=0.0,
            stop_loss=0.0,
            take_profit=0.0,
            confidence=0.0,
            strategy_version=self._strategy_version,
            reasons=reasons,
            warnings=warnings
        )
    
    def _create_emergency_decision(
        self,
        snapshot: MarketSnapshot,
        reasons: List[str],
        warnings: List[str]
    ) -> TradeDecision:
        """Create an emergency decision (close all)"""
        decision = self._create_hold_decision(snapshot, reasons, warnings)
        decision.direction = "emergency_close"
        return decision
    
    # State management passthrough methods
    def start(self):
        """Start the robot"""
        return self.state_manager.start()
    
    def pause(self):
        """Pause the robot"""
        return self.state_manager.pause()
    
    def resume(self):
        """Resume the robot"""
        return self.state_manager.resume()
    
    def emergency_stop(self, reason: str):
        """Emergency stop"""
        return self.state_manager.emergency_stop(reason)
    
    def get_state(self) -> Dict:
        """Get current state info"""
        return self.state_manager.get_state_info()


# Engine registry for managing multiple robot engines
_engine_registry: Dict[str, StrategyEngine] = {}


def get_engine(robot_id: str) -> Optional[StrategyEngine]:
    """Get engine for a robot"""
    return _engine_registry.get(robot_id)


def create_engine(
    robot_id: str,
    encryption_key: Optional[str] = None,
    filter_config: Optional[FilterConfig] = None,
    risk_config: Optional[RiskConfig] = None
) -> StrategyEngine:
    """Create and register a new engine"""
    engine = StrategyEngine(robot_id, encryption_key, filter_config, risk_config)
    _engine_registry[robot_id] = engine
    return engine


def remove_engine(robot_id: str) -> bool:
    """Remove engine from registry"""
    if robot_id in _engine_registry:
        del _engine_registry[robot_id]
        return True
    return False


def list_engines() -> List[str]:
    """List all registered engine IDs"""
    return list(_engine_registry.keys())

