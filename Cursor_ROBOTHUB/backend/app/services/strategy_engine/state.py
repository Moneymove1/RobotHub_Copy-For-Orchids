"""
Robot State Machine
Manages robot lifecycle states with 5-state model
"""
import logging
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import json

logger = logging.getLogger(__name__)


class RobotState(str, Enum):
    """Robot lifecycle states"""
    RUNNING = "running"      # Normal operation
    DEGRADED = "degraded"    # High latency, limited operation
    PAUSED = "paused"        # User-initiated pause
    HALTED = "halted"        # System halt (risk limits)
    EMERGENCY = "emergency"  # Emergency stop, close all


@dataclass
class StateTransition:
    """Record of a state transition"""
    from_state: RobotState
    to_state: RobotState
    reason: str
    timestamp: datetime
    metadata: Dict = field(default_factory=dict)


@dataclass
class RobotMetrics:
    """Metrics used for state decisions"""
    # Performance
    equity: float = 0.0
    balance: float = 0.0
    drawdown_percent: float = 0.0
    daily_pnl_percent: float = 0.0
    
    # Operational
    latency_ms: float = 0.0
    error_count: int = 0
    last_heartbeat: Optional[datetime] = None
    open_trades: int = 0
    
    # Limits
    max_drawdown: float = 20.0
    max_daily_loss: float = 5.0
    max_latency_ms: float = 500.0
    max_errors: int = 10


class RobotStateManager:
    """
    Manages robot state transitions with 5-state model
    
    State Flow:
    RUNNING <-> DEGRADED (latency/errors)
    RUNNING <-> PAUSED (user action)
    RUNNING -> HALTED (risk limits)
    ANY -> EMERGENCY (admin action)
    HALTED -> RUNNING (admin reset)
    """
    
    def __init__(self, robot_id: str, initial_state: RobotState = RobotState.PAUSED):
        self.robot_id = robot_id
        self._state = initial_state
        self._transitions: List[StateTransition] = []
        self._metrics = RobotMetrics()
        self._created_at = datetime.utcnow()
        self._state_since = datetime.utcnow()
    
    @property
    def state(self) -> RobotState:
        return self._state
    
    @property
    def is_trading_allowed(self) -> bool:
        """Check if trading is allowed in current state"""
        return self._state == RobotState.RUNNING
    
    @property
    def is_operational(self) -> bool:
        """Check if robot is operational (even if degraded)"""
        return self._state in [RobotState.RUNNING, RobotState.DEGRADED]
    
    def update_metrics(self, metrics: RobotMetrics) -> Optional[StateTransition]:
        """
        Update metrics and auto-transition state if needed
        
        Args:
            metrics: Current robot metrics
            
        Returns:
            StateTransition if state changed, None otherwise
        """
        self._metrics = metrics
        
        # Check for automatic state transitions
        new_state = self._evaluate_state()
        
        if new_state != self._state:
            return self._transition_to(new_state, "Auto-transition based on metrics")
        
        return None
    
    def _evaluate_state(self) -> RobotState:
        """Evaluate what state robot should be in based on metrics"""
        metrics = self._metrics
        
        # Emergency conditions
        if metrics.drawdown_percent >= metrics.max_drawdown * 1.5:
            return RobotState.EMERGENCY
        
        # Halt conditions
        if metrics.drawdown_percent >= metrics.max_drawdown:
            return RobotState.HALTED
        
        if abs(metrics.daily_pnl_percent) >= metrics.max_daily_loss:
            return RobotState.HALTED
        
        # Already in manual states, don't auto-change
        if self._state in [RobotState.PAUSED, RobotState.EMERGENCY]:
            return self._state
        
        if self._state == RobotState.HALTED:
            # Stay halted until manually reset
            return RobotState.HALTED
        
        # Degraded conditions
        if metrics.latency_ms > metrics.max_latency_ms:
            return RobotState.DEGRADED
        
        if metrics.error_count >= metrics.max_errors:
            return RobotState.DEGRADED
        
        # Check heartbeat
        if metrics.last_heartbeat:
            time_since_heartbeat = datetime.utcnow() - metrics.last_heartbeat
            if time_since_heartbeat > timedelta(seconds=30):
                return RobotState.DEGRADED
        
        # If currently degraded, check if conditions improved
        if self._state == RobotState.DEGRADED:
            if (metrics.latency_ms <= metrics.max_latency_ms * 0.8 and
                metrics.error_count < metrics.max_errors * 0.5):
                return RobotState.RUNNING
        
        return RobotState.RUNNING
    
    def _transition_to(
        self,
        new_state: RobotState,
        reason: str,
        metadata: Optional[Dict] = None
    ) -> StateTransition:
        """Perform state transition"""
        transition = StateTransition(
            from_state=self._state,
            to_state=new_state,
            reason=reason,
            timestamp=datetime.utcnow(),
            metadata=metadata or {}
        )
        
        self._transitions.append(transition)
        self._state = new_state
        self._state_since = datetime.utcnow()
        
        logger.info(
            f"Robot {self.robot_id} state changed: "
            f"{transition.from_state.value} -> {transition.to_state.value} "
            f"({reason})"
        )
        
        return transition
    
    def start(self) -> Optional[StateTransition]:
        """Start the robot (transition to RUNNING)"""
        if self._state == RobotState.EMERGENCY:
            logger.warning(f"Cannot start robot {self.robot_id} from EMERGENCY state")
            return None
        
        if self._state == RobotState.HALTED:
            logger.warning(f"Robot {self.robot_id} is HALTED - use reset() first")
            return None
        
        if self._state == RobotState.RUNNING:
            return None
        
        return self._transition_to(RobotState.RUNNING, "User started robot")
    
    def pause(self) -> Optional[StateTransition]:
        """Pause the robot (user-initiated)"""
        if self._state in [RobotState.PAUSED, RobotState.HALTED, RobotState.EMERGENCY]:
            return None
        
        return self._transition_to(RobotState.PAUSED, "User paused robot")
    
    def resume(self) -> Optional[StateTransition]:
        """Resume from pause"""
        if self._state != RobotState.PAUSED:
            return None
        
        return self._transition_to(RobotState.RUNNING, "User resumed robot")
    
    def halt(self, reason: str) -> StateTransition:
        """Halt the robot (system-initiated)"""
        return self._transition_to(RobotState.HALTED, f"System halt: {reason}")
    
    def emergency_stop(self, reason: str) -> StateTransition:
        """Emergency stop (highest priority)"""
        return self._transition_to(RobotState.EMERGENCY, f"EMERGENCY: {reason}")
    
    def reset(self) -> Optional[StateTransition]:
        """Reset from HALTED state (admin action)"""
        if self._state != RobotState.HALTED:
            return None
        
        return self._transition_to(RobotState.PAUSED, "Admin reset from halt")
    
    def recover_from_emergency(self) -> Optional[StateTransition]:
        """Recover from emergency state (admin action)"""
        if self._state != RobotState.EMERGENCY:
            return None
        
        return self._transition_to(RobotState.PAUSED, "Admin recovered from emergency")
    
    def get_state_info(self) -> Dict:
        """Get current state information"""
        time_in_state = datetime.utcnow() - self._state_since
        
        return {
            "robot_id": self.robot_id,
            "state": self._state.value,
            "state_since": self._state_since.isoformat(),
            "time_in_state_seconds": int(time_in_state.total_seconds()),
            "is_trading_allowed": self.is_trading_allowed,
            "is_operational": self.is_operational,
            "transition_count": len(self._transitions),
            "last_transition": self._transitions[-1].to_dict() if self._transitions else None,
            "metrics": {
                "equity": self._metrics.equity,
                "drawdown": self._metrics.drawdown_percent,
                "daily_pnl": self._metrics.daily_pnl_percent,
                "latency_ms": self._metrics.latency_ms,
                "error_count": self._metrics.error_count,
                "open_trades": self._metrics.open_trades
            }
        }
    
    def get_transition_history(self, limit: int = 10) -> List[Dict]:
        """Get recent state transitions"""
        transitions = self._transitions[-limit:]
        return [
            {
                "from_state": t.from_state.value,
                "to_state": t.to_state.value,
                "reason": t.reason,
                "timestamp": t.timestamp.isoformat(),
                "metadata": t.metadata
            }
            for t in transitions
        ]


# Factory for creating state managers
def create_state_manager(
    robot_id: str,
    initial_state: RobotState = RobotState.PAUSED
) -> RobotStateManager:
    """Create a new state manager for a robot"""
    return RobotStateManager(robot_id, initial_state)


# Add to_dict method to StateTransition
StateTransition.to_dict = lambda self: {
    "from_state": self.from_state.value,
    "to_state": self.to_state.value,
    "reason": self.reason,
    "timestamp": self.timestamp.isoformat(),
    "metadata": self.metadata
}

