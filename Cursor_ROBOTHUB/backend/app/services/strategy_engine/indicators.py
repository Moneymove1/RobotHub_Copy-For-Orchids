"""
Server-Side Indicator Calculations
All trading indicators computed on the server for IP protection
"""
import numpy as np
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class IndicatorValues:
    """Container for all calculated indicator values"""
    # RSI
    rsi: float = 50.0
    rsi_prev: float = 50.0
    
    # EMA
    ema_fast: float = 0.0
    ema_slow: float = 0.0
    ema_trend: float = 0.0
    
    # MACD
    macd_line: float = 0.0
    macd_signal: float = 0.0
    macd_histogram: float = 0.0
    
    # Bollinger Bands
    bb_upper: float = 0.0
    bb_middle: float = 0.0
    bb_lower: float = 0.0
    bb_width: float = 0.0
    
    # ADX
    adx: float = 0.0
    plus_di: float = 0.0
    minus_di: float = 0.0
    
    # ATR
    atr: float = 0.0
    
    # Stochastic
    stoch_k: float = 50.0
    stoch_d: float = 50.0
    
    # Price data
    current_price: float = 0.0
    spread: float = 0.0


class IndicatorCalculator:
    """
    Server-side indicator calculations
    These are computed on the server to protect IP
    """
    
    def __init__(self):
        self.default_periods = {
            "rsi": 14,
            "ema_fast": 9,
            "ema_slow": 21,
            "ema_trend": 200,
            "macd_fast": 12,
            "macd_slow": 26,
            "macd_signal": 9,
            "bb_period": 20,
            "bb_std": 2.0,
            "adx_period": 14,
            "atr_period": 14,
            "stoch_k": 14,
            "stoch_d": 3,
        }
    
    def calculate_all(
        self,
        ohlcv: Dict[str, List[float]],
        config: Optional[Dict] = None
    ) -> IndicatorValues:
        """
        Calculate all indicators from OHLCV data
        
        Args:
            ohlcv: Dictionary with 'open', 'high', 'low', 'close', 'volume' lists
            config: Optional custom indicator periods
            
        Returns:
            IndicatorValues with all calculated indicators
        """
        periods = {**self.default_periods, **(config or {})}
        
        close = np.array(ohlcv.get("close", []))
        high = np.array(ohlcv.get("high", []))
        low = np.array(ohlcv.get("low", []))
        
        if len(close) < 2:
            return IndicatorValues()
        
        values = IndicatorValues()
        values.current_price = close[-1] if len(close) > 0 else 0.0
        
        # Calculate RSI
        rsi_values = self.calculate_rsi(close, periods["rsi"])
        if len(rsi_values) >= 2:
            values.rsi = rsi_values[-1]
            values.rsi_prev = rsi_values[-2]
        
        # Calculate EMAs
        values.ema_fast = self.calculate_ema(close, periods["ema_fast"])
        values.ema_slow = self.calculate_ema(close, periods["ema_slow"])
        values.ema_trend = self.calculate_ema(close, periods["ema_trend"])
        
        # Calculate MACD
        macd = self.calculate_macd(
            close,
            periods["macd_fast"],
            periods["macd_slow"],
            periods["macd_signal"]
        )
        values.macd_line = macd["line"]
        values.macd_signal = macd["signal"]
        values.macd_histogram = macd["histogram"]
        
        # Calculate Bollinger Bands
        bb = self.calculate_bollinger_bands(
            close,
            periods["bb_period"],
            periods["bb_std"]
        )
        values.bb_upper = bb["upper"]
        values.bb_middle = bb["middle"]
        values.bb_lower = bb["lower"]
        values.bb_width = bb["width"]
        
        # Calculate ADX
        adx = self.calculate_adx(high, low, close, periods["adx_period"])
        values.adx = adx["adx"]
        values.plus_di = adx["plus_di"]
        values.minus_di = adx["minus_di"]
        
        # Calculate ATR
        values.atr = self.calculate_atr(high, low, close, periods["atr_period"])
        
        # Calculate Stochastic
        stoch = self.calculate_stochastic(
            high, low, close,
            periods["stoch_k"],
            periods["stoch_d"]
        )
        values.stoch_k = stoch["k"]
        values.stoch_d = stoch["d"]
        
        return values
    
    def calculate_rsi(self, prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Calculate Relative Strength Index"""
        if len(prices) < period + 1:
            return np.array([50.0])
        
        deltas = np.diff(prices)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        # Initial averages
        avg_gain = np.mean(gains[:period])
        avg_loss = np.mean(losses[:period])
        
        rsi_values = []
        
        for i in range(period, len(deltas)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
            
            if avg_loss == 0:
                rsi = 100.0
            else:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
            
            rsi_values.append(rsi)
        
        return np.array(rsi_values) if rsi_values else np.array([50.0])
    
    def calculate_ema(self, prices: np.ndarray, period: int) -> float:
        """Calculate Exponential Moving Average"""
        if len(prices) < period:
            return float(prices[-1]) if len(prices) > 0 else 0.0
        
        multiplier = 2 / (period + 1)
        ema = prices[0]
        
        for price in prices[1:]:
            ema = (price - ema) * multiplier + ema
        
        return float(ema)
    
    def calculate_sma(self, prices: np.ndarray, period: int) -> float:
        """Calculate Simple Moving Average"""
        if len(prices) < period:
            return float(np.mean(prices)) if len(prices) > 0 else 0.0
        return float(np.mean(prices[-period:]))
    
    def calculate_macd(
        self,
        prices: np.ndarray,
        fast_period: int = 12,
        slow_period: int = 26,
        signal_period: int = 9
    ) -> Dict[str, float]:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        if len(prices) < slow_period:
            return {"line": 0.0, "signal": 0.0, "histogram": 0.0}
        
        ema_fast = self._ema_series(prices, fast_period)
        ema_slow = self._ema_series(prices, slow_period)
        
        macd_line = ema_fast - ema_slow
        signal_line = self._ema_series(macd_line, signal_period)
        
        return {
            "line": float(macd_line[-1]),
            "signal": float(signal_line[-1]),
            "histogram": float(macd_line[-1] - signal_line[-1])
        }
    
    def _ema_series(self, prices: np.ndarray, period: int) -> np.ndarray:
        """Calculate EMA series for internal use"""
        if len(prices) < period:
            return prices.copy()
        
        multiplier = 2 / (period + 1)
        ema = np.zeros_like(prices)
        ema[0] = prices[0]
        
        for i in range(1, len(prices)):
            ema[i] = (prices[i] - ema[i-1]) * multiplier + ema[i-1]
        
        return ema
    
    def calculate_bollinger_bands(
        self,
        prices: np.ndarray,
        period: int = 20,
        std_dev: float = 2.0
    ) -> Dict[str, float]:
        """Calculate Bollinger Bands"""
        if len(prices) < period:
            return {"upper": 0.0, "middle": 0.0, "lower": 0.0, "width": 0.0}
        
        middle = float(np.mean(prices[-period:]))
        std = float(np.std(prices[-period:]))
        
        upper = middle + std_dev * std
        lower = middle - std_dev * std
        width = (upper - lower) / middle if middle > 0 else 0.0
        
        return {
            "upper": upper,
            "middle": middle,
            "lower": lower,
            "width": width
        }
    
    def calculate_atr(
        self,
        high: np.ndarray,
        low: np.ndarray,
        close: np.ndarray,
        period: int = 14
    ) -> float:
        """Calculate Average True Range"""
        if len(high) < period + 1:
            return 0.0
        
        tr = []
        for i in range(1, len(high)):
            tr1 = high[i] - low[i]
            tr2 = abs(high[i] - close[i-1])
            tr3 = abs(low[i] - close[i-1])
            tr.append(max(tr1, tr2, tr3))
        
        if len(tr) < period:
            return float(np.mean(tr)) if tr else 0.0
        
        return float(np.mean(tr[-period:]))
    
    def calculate_adx(
        self,
        high: np.ndarray,
        low: np.ndarray,
        close: np.ndarray,
        period: int = 14
    ) -> Dict[str, float]:
        """Calculate Average Directional Index"""
        if len(high) < period + 1:
            return {"adx": 0.0, "plus_di": 0.0, "minus_di": 0.0}
        
        # Calculate +DM and -DM
        plus_dm = []
        minus_dm = []
        tr_list = []
        
        for i in range(1, len(high)):
            up_move = high[i] - high[i-1]
            down_move = low[i-1] - low[i]
            
            if up_move > down_move and up_move > 0:
                plus_dm.append(up_move)
            else:
                plus_dm.append(0)
            
            if down_move > up_move and down_move > 0:
                minus_dm.append(down_move)
            else:
                minus_dm.append(0)
            
            # True Range
            tr1 = high[i] - low[i]
            tr2 = abs(high[i] - close[i-1])
            tr3 = abs(low[i] - close[i-1])
            tr_list.append(max(tr1, tr2, tr3))
        
        if len(tr_list) < period:
            return {"adx": 0.0, "plus_di": 0.0, "minus_di": 0.0}
        
        # Smoothed averages
        atr = float(np.mean(tr_list[-period:]))
        smoothed_plus_dm = float(np.mean(plus_dm[-period:]))
        smoothed_minus_dm = float(np.mean(minus_dm[-period:]))
        
        if atr == 0:
            return {"adx": 0.0, "plus_di": 0.0, "minus_di": 0.0}
        
        plus_di = 100 * smoothed_plus_dm / atr
        minus_di = 100 * smoothed_minus_dm / atr
        
        di_sum = plus_di + minus_di
        if di_sum == 0:
            dx = 0.0
        else:
            dx = 100 * abs(plus_di - minus_di) / di_sum
        
        return {
            "adx": dx,
            "plus_di": plus_di,
            "minus_di": minus_di
        }
    
    def calculate_stochastic(
        self,
        high: np.ndarray,
        low: np.ndarray,
        close: np.ndarray,
        k_period: int = 14,
        d_period: int = 3
    ) -> Dict[str, float]:
        """Calculate Stochastic Oscillator"""
        if len(high) < k_period:
            return {"k": 50.0, "d": 50.0}
        
        # Calculate %K
        highest_high = float(np.max(high[-k_period:]))
        lowest_low = float(np.min(low[-k_period:]))
        current_close = float(close[-1])
        
        if highest_high == lowest_low:
            k = 50.0
        else:
            k = 100 * (current_close - lowest_low) / (highest_high - lowest_low)
        
        # Calculate %D (simple moving average of %K)
        # For simplicity, we use %K as %D for latest value
        d = k  # In production, this would be SMA of K values
        
        return {"k": k, "d": d}


# Singleton instance
indicator_calculator = IndicatorCalculator()

