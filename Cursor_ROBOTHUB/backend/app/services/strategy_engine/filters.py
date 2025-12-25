"""
Market Filters for Trading
Filters signals based on news, spread, session, and volatility
"""
import logging
from typing import Dict, Optional, List, Tuple
from datetime import datetime, time, timedelta
from dataclasses import dataclass
from enum import Enum
import pytz

logger = logging.getLogger(__name__)


class TradingSession(str, Enum):
    """Major trading sessions"""
    ASIAN = "asian"
    EUROPEAN = "european"
    AMERICAN = "american"
    OVERLAP_EU_US = "overlap_eu_us"
    CLOSED = "closed"


@dataclass
class FilterResult:
    """Result of filter checks"""
    can_trade: bool
    reasons: List[str]
    active_session: TradingSession
    spread_ok: bool
    news_ok: bool
    volatility_ok: bool
    time_ok: bool


@dataclass
class FilterConfig:
    """Configuration for market filters"""
    # Spread filter
    max_spread_pips: float = 3.0
    
    # Session filter
    allowed_sessions: List[TradingSession] = None
    trading_hours_start: int = 8  # Server time
    trading_hours_end: int = 20
    trade_on_friday: bool = True
    friday_close_hour: int = 18
    
    # News filter
    news_before_minutes: int = 30
    news_after_minutes: int = 30
    
    # Volatility filter
    min_atr_pips: float = 5.0
    max_atr_pips: float = 100.0
    
    def __post_init__(self):
        if self.allowed_sessions is None:
            self.allowed_sessions = [
                TradingSession.EUROPEAN,
                TradingSession.AMERICAN,
                TradingSession.OVERLAP_EU_US
            ]


class MarketFilters:
    """
    Market filtering system
    Prevents trading during unfavorable conditions
    """
    
    def __init__(self, config: Optional[FilterConfig] = None):
        self.config = config or FilterConfig()
        self._upcoming_news: List[Dict] = []
    
    def check_all(
        self,
        spread: float,
        atr: float,
        symbol: str,
        current_time: Optional[datetime] = None
    ) -> FilterResult:
        """
        Check all filters
        
        Args:
            spread: Current spread in pips
            atr: Current ATR in pips
            symbol: Trading symbol
            current_time: Current time (defaults to now)
            
        Returns:
            FilterResult with can_trade and reasons
        """
        if current_time is None:
            current_time = datetime.utcnow()
        
        reasons = []
        
        # Check spread
        spread_ok = self._check_spread(spread)
        if not spread_ok:
            reasons.append(f"Spread too high: {spread:.1f} pips (max: {self.config.max_spread_pips})")
        
        # Check session and time
        session = self._get_current_session(current_time)
        time_ok = self._check_trading_hours(current_time, session)
        if not time_ok:
            reasons.append(f"Outside trading hours or session: {session.value}")
        
        # Check news
        news_ok = self._check_news_filter(current_time, symbol)
        if not news_ok:
            reasons.append("News event filter active")
        
        # Check volatility
        volatility_ok = self._check_volatility(atr)
        if not volatility_ok:
            reasons.append(f"Volatility out of range: ATR {atr:.1f} pips")
        
        can_trade = spread_ok and time_ok and news_ok and volatility_ok
        
        return FilterResult(
            can_trade=can_trade,
            reasons=reasons,
            active_session=session,
            spread_ok=spread_ok,
            news_ok=news_ok,
            volatility_ok=volatility_ok,
            time_ok=time_ok
        )
    
    def _check_spread(self, spread: float) -> bool:
        """Check if spread is acceptable"""
        return spread <= self.config.max_spread_pips
    
    def _get_current_session(self, current_time: datetime) -> TradingSession:
        """Determine current trading session based on time"""
        # Convert to UTC if needed
        if current_time.tzinfo is None:
            current_time = current_time.replace(tzinfo=pytz.UTC)
        else:
            current_time = current_time.astimezone(pytz.UTC)
        
        hour = current_time.hour
        weekday = current_time.weekday()
        
        # Weekend
        if weekday >= 5:  # Saturday = 5, Sunday = 6
            return TradingSession.CLOSED
        
        # Session times (UTC)
        # Asian: 00:00 - 09:00
        # European: 07:00 - 16:00
        # American: 12:00 - 21:00
        
        if 12 <= hour < 16:
            return TradingSession.OVERLAP_EU_US
        elif 0 <= hour < 9:
            return TradingSession.ASIAN
        elif 7 <= hour < 16:
            return TradingSession.EUROPEAN
        elif 12 <= hour < 21:
            return TradingSession.AMERICAN
        else:
            return TradingSession.CLOSED
    
    def _check_trading_hours(
        self,
        current_time: datetime,
        session: TradingSession
    ) -> bool:
        """Check if within allowed trading hours"""
        # Check if session is allowed
        if session not in self.config.allowed_sessions:
            return False
        
        if session == TradingSession.CLOSED:
            return False
        
        hour = current_time.hour
        weekday = current_time.weekday()
        
        # Friday special handling
        if weekday == 4:  # Friday
            if not self.config.trade_on_friday:
                return False
            if hour >= self.config.friday_close_hour:
                return False
        
        # General trading hours
        if hour < self.config.trading_hours_start or hour >= self.config.trading_hours_end:
            return False
        
        return True
    
    def _check_news_filter(
        self,
        current_time: datetime,
        symbol: str
    ) -> bool:
        """Check if near a high-impact news event"""
        if not self._upcoming_news:
            return True  # No news data, allow trading
        
        # Extract currencies from symbol
        currencies = self._extract_currencies(symbol)
        
        for news in self._upcoming_news:
            news_time = news.get("time")
            news_currency = news.get("currency", "")
            impact = news.get("impact", "low")
            
            # Only filter high impact news
            if impact.lower() not in ["high", "critical"]:
                continue
            
            # Check if news affects this symbol
            if news_currency not in currencies:
                continue
            
            # Check if within news window
            if news_time:
                time_diff = abs((news_time - current_time).total_seconds() / 60)
                if time_diff < self.config.news_before_minutes:
                    return False
                if time_diff < self.config.news_after_minutes and news_time < current_time:
                    return False
        
        return True
    
    def _extract_currencies(self, symbol: str) -> List[str]:
        """Extract currency codes from symbol"""
        # Handle common formats: EURUSD, EUR/USD, XAUUSD
        symbol = symbol.upper().replace("/", "").replace(".", "")
        
        # Special cases
        if symbol.startswith("XAU"):
            return ["XAU", "USD", symbol[3:6]]
        if symbol.startswith("XAG"):
            return ["XAG", "USD", symbol[3:6]]
        
        # Standard forex pairs
        if len(symbol) >= 6:
            return [symbol[:3], symbol[3:6]]
        
        return [symbol]
    
    def _check_volatility(self, atr: float) -> bool:
        """Check if volatility is within acceptable range"""
        return self.config.min_atr_pips <= atr <= self.config.max_atr_pips
    
    def update_news_calendar(self, news_events: List[Dict]):
        """
        Update upcoming news events
        
        Args:
            news_events: List of dicts with 'time', 'currency', 'impact', 'event'
        """
        self._upcoming_news = news_events
        logger.info(f"Updated news calendar with {len(news_events)} events")
    
    def get_next_trading_window(self, current_time: Optional[datetime] = None) -> Tuple[datetime, TradingSession]:
        """Get next available trading window"""
        if current_time is None:
            current_time = datetime.utcnow()
        
        # Check next 7 days
        for hours in range(0, 168, 1):  # Up to 7 days
            check_time = current_time + timedelta(hours=hours)
            session = self._get_current_session(check_time)
            
            if self._check_trading_hours(check_time, session):
                return check_time, session
        
        return current_time + timedelta(days=7), TradingSession.EUROPEAN


# Singleton instance
market_filters = MarketFilters()

