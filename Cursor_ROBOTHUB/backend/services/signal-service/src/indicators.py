"""
Technical Indicators Service
Adapted from Auto-GPT-MetaTrader-Plugin indicators.py for RobotTraderHub
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class SignalType(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    NEUTRAL = "NEUTRAL"


@dataclass
class IndicatorResult:
    name: str
    value: float
    signal: SignalType
    details: Optional[Dict[str, Any]] = None


@dataclass
class Candlestick:
    time: str
    open: float
    high: float
    low: float
    close: float
    volume: int


class TechnicalIndicators:
    """
    Technical analysis indicators for trading signals
    """
    
    @staticmethod
    def _prepare_dataframe(candlesticks: List[Dict[str, Any]]) -> pd.DataFrame:
        """Convert candlestick data to DataFrame"""
        df = pd.DataFrame(candlesticks)
        df = df.dropna()
        return df
    
    @staticmethod
    def rsi(
        candlesticks: List[Dict[str, Any]],
        period: int = 14,
        overbought: float = 70,
        oversold: float = 30
    ) -> IndicatorResult:
        """
        Relative Strength Index (RSI)
        - RSI > 70: Overbought (potential sell signal)
        - RSI < 30: Oversold (potential buy signal)
        """
        df = TechnicalIndicators._prepare_dataframe(candlesticks)
        
        if len(df) < period + 1:
            return IndicatorResult(
                name="RSI",
                value=50.0,
                signal=SignalType.NEUTRAL,
                details={"error": "Not enough data"}
            )
        
        # Calculate price changes
        delta = df['close'].diff()
        
        # Separate gains and losses
        gains = delta.where(delta > 0, 0.0)
        losses = (-delta.where(delta < 0, 0.0))
        
        # Calculate average gains and losses
        avg_gain = gains.rolling(window=period).mean()
        avg_loss = losses.rolling(window=period).mean()
        
        # Calculate RS and RSI
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        current_rsi = float(rsi.iloc[-1])
        
        # Determine signal
        if current_rsi >= overbought:
            signal = SignalType.SELL
        elif current_rsi <= oversold:
            signal = SignalType.BUY
        else:
            signal = SignalType.NEUTRAL
        
        return IndicatorResult(
            name="RSI",
            value=current_rsi,
            signal=signal,
            details={
                "period": period,
                "overbought": overbought,
                "oversold": oversold
            }
        )
    
    @staticmethod
    def sma(
        candlesticks: List[Dict[str, Any]],
        period: int = 20
    ) -> IndicatorResult:
        """Simple Moving Average (SMA)"""
        df = TechnicalIndicators._prepare_dataframe(candlesticks)
        
        if len(df) < period:
            return IndicatorResult(
                name="SMA",
                value=0.0,
                signal=SignalType.NEUTRAL,
                details={"error": "Not enough data"}
            )
        
        sma = df['close'].rolling(window=period).mean()
        current_sma = float(sma.iloc[-1])
        current_price = float(df['close'].iloc[-1])
        
        # Signal based on price vs SMA
        if current_price > current_sma:
            signal = SignalType.BUY
        elif current_price < current_sma:
            signal = SignalType.SELL
        else:
            signal = SignalType.NEUTRAL
        
        return IndicatorResult(
            name=f"SMA({period})",
            value=current_sma,
            signal=signal,
            details={
                "period": period,
                "current_price": current_price,
                "difference": current_price - current_sma
            }
        )
    
    @staticmethod
    def ema(
        candlesticks: List[Dict[str, Any]],
        period: int = 20
    ) -> IndicatorResult:
        """Exponential Moving Average (EMA)"""
        df = TechnicalIndicators._prepare_dataframe(candlesticks)
        
        if len(df) < period:
            return IndicatorResult(
                name="EMA",
                value=0.0,
                signal=SignalType.NEUTRAL,
                details={"error": "Not enough data"}
            )
        
        ema = df['close'].ewm(span=period, adjust=False).mean()
        current_ema = float(ema.iloc[-1])
        current_price = float(df['close'].iloc[-1])
        
        if current_price > current_ema:
            signal = SignalType.BUY
        elif current_price < current_ema:
            signal = SignalType.SELL
        else:
            signal = SignalType.NEUTRAL
        
        return IndicatorResult(
            name=f"EMA({period})",
            value=current_ema,
            signal=signal,
            details={
                "period": period,
                "current_price": current_price,
                "difference": current_price - current_ema
            }
        )
    
    @staticmethod
    def macd(
        candlesticks: List[Dict[str, Any]],
        fast_period: int = 12,
        slow_period: int = 26,
        signal_period: int = 9
    ) -> IndicatorResult:
        """
        Moving Average Convergence Divergence (MACD)
        - MACD above signal line: Bullish
        - MACD below signal line: Bearish
        """
        df = TechnicalIndicators._prepare_dataframe(candlesticks)
        
        if len(df) < slow_period + signal_period:
            return IndicatorResult(
                name="MACD",
                value=0.0,
                signal=SignalType.NEUTRAL,
                details={"error": "Not enough data"}
            )
        
        # Calculate EMAs
        ema_fast = df['close'].ewm(span=fast_period, adjust=False).mean()
        ema_slow = df['close'].ewm(span=slow_period, adjust=False).mean()
        
        # MACD line
        macd_line = ema_fast - ema_slow
        
        # Signal line
        signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
        
        # Histogram
        histogram = macd_line - signal_line
        
        current_macd = float(macd_line.iloc[-1])
        current_signal = float(signal_line.iloc[-1])
        current_histogram = float(histogram.iloc[-1])
        
        # Determine signal
        if current_macd > current_signal and current_histogram > 0:
            signal = SignalType.BUY
        elif current_macd < current_signal and current_histogram < 0:
            signal = SignalType.SELL
        else:
            signal = SignalType.NEUTRAL
        
        return IndicatorResult(
            name="MACD",
            value=current_macd,
            signal=signal,
            details={
                "macd_line": current_macd,
                "signal_line": current_signal,
                "histogram": current_histogram,
                "fast_period": fast_period,
                "slow_period": slow_period,
                "signal_period": signal_period
            }
        )
    
    @staticmethod
    def bollinger_bands(
        candlesticks: List[Dict[str, Any]],
        period: int = 20,
        std_dev: float = 2.0
    ) -> IndicatorResult:
        """
        Bollinger Bands
        - Price near upper band: Overbought
        - Price near lower band: Oversold
        """
        df = TechnicalIndicators._prepare_dataframe(candlesticks)
        
        if len(df) < period:
            return IndicatorResult(
                name="Bollinger Bands",
                value=0.0,
                signal=SignalType.NEUTRAL,
                details={"error": "Not enough data"}
            )
        
        # Calculate middle band (SMA)
        middle_band = df['close'].rolling(window=period).mean()
        
        # Calculate standard deviation
        rolling_std = df['close'].rolling(window=period).std()
        
        # Upper and lower bands
        upper_band = middle_band + (rolling_std * std_dev)
        lower_band = middle_band - (rolling_std * std_dev)
        
        current_price = float(df['close'].iloc[-1])
        current_upper = float(upper_band.iloc[-1])
        current_lower = float(lower_band.iloc[-1])
        current_middle = float(middle_band.iloc[-1])
        
        # Calculate position within bands (0 = lower, 1 = upper)
        band_width = current_upper - current_lower
        if band_width > 0:
            position = (current_price - current_lower) / band_width
        else:
            position = 0.5
        
        # Determine signal
        if position >= 0.95:
            signal = SignalType.SELL  # Near upper band
        elif position <= 0.05:
            signal = SignalType.BUY   # Near lower band
        else:
            signal = SignalType.NEUTRAL
        
        return IndicatorResult(
            name="Bollinger Bands",
            value=position,
            signal=signal,
            details={
                "upper_band": current_upper,
                "middle_band": current_middle,
                "lower_band": current_lower,
                "current_price": current_price,
                "position": position,
                "band_width": band_width
            }
        )
    
    @staticmethod
    def stochastic(
        candlesticks: List[Dict[str, Any]],
        k_period: int = 14,
        d_period: int = 3,
        overbought: float = 80,
        oversold: float = 20
    ) -> IndicatorResult:
        """
        Stochastic Oscillator
        - %K > 80: Overbought
        - %K < 20: Oversold
        """
        df = TechnicalIndicators._prepare_dataframe(candlesticks)
        
        if len(df) < k_period + d_period:
            return IndicatorResult(
                name="Stochastic",
                value=50.0,
                signal=SignalType.NEUTRAL,
                details={"error": "Not enough data"}
            )
        
        # Calculate %K
        low_min = df['low'].rolling(window=k_period).min()
        high_max = df['high'].rolling(window=k_period).max()
        
        k_line = 100 * (df['close'] - low_min) / (high_max - low_min)
        
        # Calculate %D (SMA of %K)
        d_line = k_line.rolling(window=d_period).mean()
        
        current_k = float(k_line.iloc[-1])
        current_d = float(d_line.iloc[-1])
        
        # Determine signal
        if current_k >= overbought and current_k > current_d:
            signal = SignalType.SELL
        elif current_k <= oversold and current_k < current_d:
            signal = SignalType.BUY
        else:
            signal = SignalType.NEUTRAL
        
        return IndicatorResult(
            name="Stochastic",
            value=current_k,
            signal=signal,
            details={
                "k_line": current_k,
                "d_line": current_d,
                "k_period": k_period,
                "d_period": d_period,
                "overbought": overbought,
                "oversold": oversold
            }
        )
    
    @staticmethod
    def adx(
        candlesticks: List[Dict[str, Any]],
        period: int = 14,
        trend_threshold: float = 25
    ) -> IndicatorResult:
        """
        Average Directional Index (ADX)
        - ADX > 25: Strong trend
        - ADX < 20: Weak trend / ranging
        """
        df = TechnicalIndicators._prepare_dataframe(candlesticks)
        
        if len(df) < period * 2:
            return IndicatorResult(
                name="ADX",
                value=0.0,
                signal=SignalType.NEUTRAL,
                details={"error": "Not enough data"}
            )
        
        # Calculate True Range
        df['tr'] = np.maximum(
            df['high'] - df['low'],
            np.maximum(
                abs(df['high'] - df['close'].shift(1)),
                abs(df['low'] - df['close'].shift(1))
            )
        )
        
        # Calculate +DM and -DM
        df['plus_dm'] = np.where(
            (df['high'] - df['high'].shift(1)) > (df['low'].shift(1) - df['low']),
            np.maximum(df['high'] - df['high'].shift(1), 0),
            0
        )
        df['minus_dm'] = np.where(
            (df['low'].shift(1) - df['low']) > (df['high'] - df['high'].shift(1)),
            np.maximum(df['low'].shift(1) - df['low'], 0),
            0
        )
        
        # Smooth the values
        atr = df['tr'].rolling(window=period).mean()
        plus_di = 100 * (df['plus_dm'].rolling(window=period).mean() / atr)
        minus_di = 100 * (df['minus_dm'].rolling(window=period).mean() / atr)
        
        # Calculate DX and ADX
        dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
        adx = dx.rolling(window=period).mean()
        
        current_adx = float(adx.iloc[-1])
        current_plus_di = float(plus_di.iloc[-1])
        current_minus_di = float(minus_di.iloc[-1])
        
        # Determine signal
        if current_adx >= trend_threshold:
            if current_plus_di > current_minus_di:
                signal = SignalType.BUY
            else:
                signal = SignalType.SELL
        else:
            signal = SignalType.NEUTRAL
        
        return IndicatorResult(
            name="ADX",
            value=current_adx,
            signal=signal,
            details={
                "adx": current_adx,
                "plus_di": current_plus_di,
                "minus_di": current_minus_di,
                "period": period,
                "trend_threshold": trend_threshold,
                "is_trending": current_adx >= trend_threshold
            }
        )
    
    @staticmethod
    def fibonacci_retracements(
        high: float,
        low: float
    ) -> Dict[str, float]:
        """Calculate Fibonacci retracement levels"""
        diff = high - low
        
        levels = {
            "0.0%": high,
            "23.6%": high - (0.236 * diff),
            "38.2%": high - (0.382 * diff),
            "50.0%": high - (0.5 * diff),
            "61.8%": high - (0.618 * diff),
            "78.6%": high - (0.786 * diff),
            "100.0%": low
        }
        
        return levels
    
    @staticmethod
    def atr(
        candlesticks: List[Dict[str, Any]],
        period: int = 14
    ) -> IndicatorResult:
        """Average True Range (ATR) - Volatility indicator"""
        df = TechnicalIndicators._prepare_dataframe(candlesticks)
        
        if len(df) < period + 1:
            return IndicatorResult(
                name="ATR",
                value=0.0,
                signal=SignalType.NEUTRAL,
                details={"error": "Not enough data"}
            )
        
        # Calculate True Range
        df['tr'] = np.maximum(
            df['high'] - df['low'],
            np.maximum(
                abs(df['high'] - df['close'].shift(1)),
                abs(df['low'] - df['close'].shift(1))
            )
        )
        
        atr = df['tr'].rolling(window=period).mean()
        current_atr = float(atr.iloc[-1])
        
        return IndicatorResult(
            name=f"ATR({period})",
            value=current_atr,
            signal=SignalType.NEUTRAL,  # ATR doesn't give buy/sell signals
            details={
                "period": period,
                "atr_pips": current_atr * 10000 if current_atr < 1 else current_atr
            }
        )
    
    @staticmethod
    def calculate_all(
        candlesticks: List[Dict[str, Any]],
        rsi_period: int = 14,
        sma_period: int = 20,
        ema_period: int = 20
    ) -> Dict[str, IndicatorResult]:
        """Calculate all indicators at once"""
        return {
            "rsi": TechnicalIndicators.rsi(candlesticks, rsi_period),
            "sma": TechnicalIndicators.sma(candlesticks, sma_period),
            "ema": TechnicalIndicators.ema(candlesticks, ema_period),
            "macd": TechnicalIndicators.macd(candlesticks),
            "bollinger": TechnicalIndicators.bollinger_bands(candlesticks),
            "stochastic": TechnicalIndicators.stochastic(candlesticks),
            "adx": TechnicalIndicators.adx(candlesticks),
            "atr": TechnicalIndicators.atr(candlesticks)
        }
    
    @staticmethod
    def get_consensus_signal(
        indicators: Dict[str, IndicatorResult],
        min_agreement: int = 3
    ) -> Tuple[SignalType, float]:
        """
        Get consensus signal from multiple indicators
        Returns signal type and confidence (0-1)
        """
        buy_count = 0
        sell_count = 0
        total = 0
        
        for indicator in indicators.values():
            if indicator.signal == SignalType.BUY:
                buy_count += 1
            elif indicator.signal == SignalType.SELL:
                sell_count += 1
            total += 1
        
        if buy_count >= min_agreement:
            return SignalType.BUY, buy_count / total
        elif sell_count >= min_agreement:
            return SignalType.SELL, sell_count / total
        else:
            return SignalType.NEUTRAL, max(buy_count, sell_count) / total

