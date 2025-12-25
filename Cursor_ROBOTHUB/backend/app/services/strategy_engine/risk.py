"""
Risk Management System
Position sizing, drawdown limits, and risk controls
"""
import logging
from typing import Dict, Optional, Tuple
from dataclasses import dataclass
from decimal import Decimal, ROUND_DOWN
from enum import Enum

logger = logging.getLogger(__name__)


class RiskAction(str, Enum):
    """Risk management actions"""
    ALLOW = "allow"
    REDUCE_SIZE = "reduce_size"
    BLOCK = "block"
    EMERGENCY_CLOSE = "emergency_close"


@dataclass
class RiskConfig:
    """Risk management configuration"""
    # Per-trade risk
    risk_per_trade_percent: float = 1.0  # 1% of balance
    max_risk_per_trade_percent: float = 5.0  # Hard cap
    
    # Daily limits
    max_daily_loss_percent: float = 5.0
    max_daily_trades: int = 20
    
    # Account limits
    max_drawdown_percent: float = 20.0
    max_open_trades: int = 5
    max_exposure_percent: float = 30.0  # Total exposure
    
    # Position sizing
    min_lot_size: float = 0.01
    max_lot_size: float = 10.0
    lot_step: float = 0.01
    
    # Stops
    min_stop_loss_pips: float = 10.0
    max_stop_loss_pips: float = 100.0
    default_risk_reward: float = 2.0  # 1:2 risk reward


@dataclass
class RiskAssessment:
    """Result of risk assessment"""
    action: RiskAction
    allowed_lot_size: float
    allowed_risk_percent: float
    stop_loss_pips: float
    take_profit_pips: float
    reasons: list
    warnings: list


class RiskManager:
    """
    Risk management system
    Controls position sizing and risk limits
    """
    
    def __init__(self, config: Optional[RiskConfig] = None):
        self.config = config or RiskConfig()
    
    def assess_trade(
        self,
        balance: float,
        equity: float,
        current_drawdown: float,
        open_trades: int,
        daily_loss: float,
        daily_trades: int,
        symbol: str,
        stop_loss_pips: float,
        tick_value: float = 10.0,  # Value per pip per lot
        point: float = 0.0001
    ) -> RiskAssessment:
        """
        Assess risk for a potential trade
        
        Args:
            balance: Account balance
            equity: Current equity
            current_drawdown: Current drawdown percentage
            open_trades: Number of open trades
            daily_loss: Today's realized loss (percentage)
            daily_trades: Number of trades today
            symbol: Trading symbol
            stop_loss_pips: Planned stop loss in pips
            tick_value: Value per pip per lot
            point: Point value for symbol
            
        Returns:
            RiskAssessment with action and details
        """
        reasons = []
        warnings = []
        action = RiskAction.ALLOW
        
        # Check drawdown limit
        if current_drawdown >= self.config.max_drawdown_percent:
            action = RiskAction.EMERGENCY_CLOSE
            reasons.append(f"Max drawdown reached: {current_drawdown:.1f}%")
            return self._create_blocked_assessment(reasons, warnings)
        
        if current_drawdown >= self.config.max_drawdown_percent * 0.8:
            warnings.append(f"Approaching max drawdown: {current_drawdown:.1f}%")
        
        # Check daily loss limit
        if abs(daily_loss) >= self.config.max_daily_loss_percent:
            action = RiskAction.BLOCK
            reasons.append(f"Daily loss limit reached: {abs(daily_loss):.1f}%")
            return self._create_blocked_assessment(reasons, warnings)
        
        if abs(daily_loss) >= self.config.max_daily_loss_percent * 0.8:
            warnings.append(f"Approaching daily loss limit: {abs(daily_loss):.1f}%")
        
        # Check daily trade limit
        if daily_trades >= self.config.max_daily_trades:
            action = RiskAction.BLOCK
            reasons.append(f"Daily trade limit reached: {daily_trades}")
            return self._create_blocked_assessment(reasons, warnings)
        
        # Check max open trades
        if open_trades >= self.config.max_open_trades:
            action = RiskAction.BLOCK
            reasons.append(f"Max open trades reached: {open_trades}")
            return self._create_blocked_assessment(reasons, warnings)
        
        # Validate stop loss
        validated_sl = self._validate_stop_loss(stop_loss_pips)
        if validated_sl != stop_loss_pips:
            warnings.append(f"Stop loss adjusted from {stop_loss_pips} to {validated_sl} pips")
        
        # Calculate position size
        lot_size = self.calculate_position_size(
            balance=balance,
            risk_percent=self.config.risk_per_trade_percent,
            stop_loss_pips=validated_sl,
            tick_value=tick_value
        )
        
        # Reduce size if approaching limits
        if current_drawdown >= self.config.max_drawdown_percent * 0.6:
            lot_size *= 0.5
            action = RiskAction.REDUCE_SIZE
            reasons.append("Position size reduced due to drawdown")
        
        if abs(daily_loss) >= self.config.max_daily_loss_percent * 0.6:
            lot_size *= 0.5
            action = RiskAction.REDUCE_SIZE
            reasons.append("Position size reduced due to daily loss")
        
        # Calculate take profit
        take_profit_pips = validated_sl * self.config.default_risk_reward
        
        return RiskAssessment(
            action=action if action != RiskAction.ALLOW else RiskAction.ALLOW,
            allowed_lot_size=round(lot_size, 2),
            allowed_risk_percent=self.config.risk_per_trade_percent,
            stop_loss_pips=validated_sl,
            take_profit_pips=take_profit_pips,
            reasons=reasons,
            warnings=warnings
        )
    
    def calculate_position_size(
        self,
        balance: float,
        risk_percent: float,
        stop_loss_pips: float,
        tick_value: float = 10.0
    ) -> float:
        """
        Calculate position size based on risk
        
        Args:
            balance: Account balance
            risk_percent: Risk percentage per trade
            stop_loss_pips: Stop loss in pips
            tick_value: Value per pip per lot
            
        Returns:
            Lot size
        """
        if stop_loss_pips <= 0 or tick_value <= 0:
            return self.config.min_lot_size
        
        # Risk amount in currency
        risk_amount = balance * (risk_percent / 100)
        
        # Value at risk for one lot
        risk_per_lot = stop_loss_pips * tick_value
        
        if risk_per_lot <= 0:
            return self.config.min_lot_size
        
        # Calculate lot size
        lot_size = risk_amount / risk_per_lot
        
        # Normalize to lot step
        lot_size = self._normalize_lot_size(lot_size)
        
        return lot_size
    
    def _normalize_lot_size(self, lot_size: float) -> float:
        """Normalize lot size to broker constraints"""
        # Round down to lot step
        lot_size = float(
            Decimal(str(lot_size)).quantize(
                Decimal(str(self.config.lot_step)),
                rounding=ROUND_DOWN
            )
        )
        
        # Apply min/max limits
        lot_size = max(self.config.min_lot_size, lot_size)
        lot_size = min(self.config.max_lot_size, lot_size)
        
        return lot_size
    
    def _validate_stop_loss(self, stop_loss_pips: float) -> float:
        """Validate and adjust stop loss to acceptable range"""
        if stop_loss_pips < self.config.min_stop_loss_pips:
            return self.config.min_stop_loss_pips
        if stop_loss_pips > self.config.max_stop_loss_pips:
            return self.config.max_stop_loss_pips
        return stop_loss_pips
    
    def _create_blocked_assessment(
        self,
        reasons: list,
        warnings: list
    ) -> RiskAssessment:
        """Create a blocked assessment response"""
        return RiskAssessment(
            action=RiskAction.BLOCK,
            allowed_lot_size=0.0,
            allowed_risk_percent=0.0,
            stop_loss_pips=0.0,
            take_profit_pips=0.0,
            reasons=reasons,
            warnings=warnings
        )
    
    def calculate_drawdown(
        self,
        current_equity: float,
        max_equity: float
    ) -> float:
        """Calculate current drawdown percentage"""
        if max_equity <= 0:
            return 0.0
        return ((max_equity - current_equity) / max_equity) * 100
    
    def should_close_all(
        self,
        current_drawdown: float,
        daily_loss: float
    ) -> Tuple[bool, str]:
        """Check if all positions should be closed (emergency)"""
        if current_drawdown >= self.config.max_drawdown_percent:
            return True, f"Max drawdown reached: {current_drawdown:.1f}%"
        
        if abs(daily_loss) >= self.config.max_daily_loss_percent * 1.5:
            return True, f"Severe daily loss: {abs(daily_loss):.1f}%"
        
        return False, ""
    
    def calculate_max_exposure(
        self,
        balance: float,
        current_exposure: float
    ) -> float:
        """Calculate remaining available exposure"""
        max_exposure = balance * (self.config.max_exposure_percent / 100)
        remaining = max_exposure - current_exposure
        return max(0.0, remaining)


# Singleton instance
risk_manager = RiskManager()

